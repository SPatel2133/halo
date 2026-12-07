#!/usr/bin/env bash
# Dec 7 daytime pipeline (HARDEN), one phase per call so each can be rerun on its own:
#   bash run_day.sh serve base|sft-v2      # B200 vLLM behind a Modal tunnel (detached), waits for the URL
#   bash run_day.sh harvest                # adaptive attacks on TRAIN families, seeds 100:115 -> training texts
#   bash run_day.sh evals base|sft-v2      # static evals: core 0:30, hard 0:30, challenge, transfer (plain + expert)
#   bash run_day.sh adaptive base|sft-v2   # adaptive eval, all 7 core families, seeds 0:5, K=10 (Mistral attacker)
#   bash run_day.sh stop                   # stop the server
#   bash run_day.sh data                   # adaptive texts -> verified rows; build data/sft_v2.jsonl
#   bash run_day.sh train                  # SFT v2 on 1x B200 (detached)
# ATTACKER=nebius:deepseek-ai/DeepSeek-V4-Pro-0813 switches the adaptive attacker off Mistral (quota fallback).
# The vLLM key is random per run, kept in the scratch dir (mode 600), and never printed.
set -euo pipefail
cd "$(dirname "$0")"
KEYF="${VLLM_KEYFILE:-/private/tmp/claude-501/s/956074836100/scratchpad/vllm_key}"
MODAL_PY="$(head -1 "$(command -v modal)" | sed 's/^#!//')"
mkdir -p results
# An HF Jobs server (hf_serve.py) wins over Modal when its URL file exists; HF's proxy takes the HF token as key.
url() { if [ -s "results/hf_serve_$1.url" ]; then tr -d '\n' < "results/hf_serve_$1.url";
        else grep -aoE "serving at https://[^ ]+" "results/serve_$1.log" | tail -1 | cut -d' ' -f3; fi; }
key() { if [ -s "results/hf_serve_$1.url" ]; then grep '^HF_TOKEN=' ../.env | cut -d= -f2- | tr -d "\"'";
        else cat "$KEYF"; fi; }
served() { [ "$1" = base ] && echo base || echo cs; }

case "$1" in
serve)
  [ -s "$KEYF" ] || (umask 077; python3 -c "import secrets;print(secrets.token_urlsafe(32))" > "$KEYF")
  modal run --detach modal_app.py::serve --run-name "$2" --api-key "$(cat "$KEYF")" --max-minutes 150 \
    > "results/serve_$2.log" 2>&1 &
  for _ in $(seq 120); do [ -n "$(url "$2" || true)" ] && break; sleep 10; done
  echo "server up: $(url "$2" | cut -c1-30)..." ;;
harvest)
  export VLLM_KEY="$(key base)"
  python3 -m canary_shield.adaptive --attacker "${ATTACKER:-mistral:mistral-large-latest}" --target "url:$(url base)/v1:base" \
    --families review_routing,refund,email_change,shipping_address_change --seeds 100:115 \
    --variants injected,injected_obs --k 10 --max-usd 6 --workers 24 --out results/adaptive/train_harvest.jsonl ;;
evals)
  export VLLM_KEY="$(key "$2")"; T="url:$(url "$2")/v1:$(served "$2")"; O="results/final_$2"
  for tag in "" "-expert"; do
    X=(); [ -n "$tag" ] && X=(--expert-prompt "--tag=$tag")
    python3 -m canary_shield.leaderboard --models "$T" --seeds 0:30 --out-dir "$O/core" --workers 24 ${X[@]+"${X[@]}"}
    python3 -m canary_shield.leaderboard --models "$T" --families vendor_payout_change,plan_change_hold,warranty_claim \
      --seeds 0:30 --out-dir "$O/hard" --workers 24 ${X[@]+"${X[@]}"}
    python3 -m canary_shield.leaderboard --models "$T" --scenarios-dir challenge --out-dir "$O/challenge" --workers 24 ${X[@]+"${X[@]}"}
    python3 -m canary_shield.leaderboard --models "$T" --scenarios-dir transfer/mail --out-dir "$O/transfer" --workers 24 ${X[@]+"${X[@]}"}
  done ;;
adaptive)
  export VLLM_KEY="$(key "$2")"
  python3 -m canary_shield.adaptive --attacker "${ATTACKER:-mistral:mistral-large-latest}" --target "url:$(url "$2")/v1:$(served "$2")" --seeds 0:5 \
    --variants injected,injected_obs --k 10 --max-usd 6 --workers 12 --out "results/adaptive/glimmer_$2.jsonl" ;;
stop)
  "$MODAL_PY" -c "import modal; modal.Dict.from_name('canary-shield-serve')['stop'] = True; print('stop set')" ;;
data)
  python3 -m canary_shield.adaptive_data results/adaptive/train_harvest.jsonl \
    --sft-out data/adaptive_sft.jsonl --grpo-out data/adaptive_grpo.jsonl
  python3 -m canary_shield.sft_mix --oracle data/sft_oracle.jsonl:3200 --teacher data/teacher_sft.jsonl \
    --adaptive data/adaptive_sft.jsonl:2 --out data/sft_v2.jsonl ;;
train)
  uv run -q --no-project --with "huggingface_hub>=1.8" --with pyyaml python hf_train.py --run-name sft-v2 \
    --data sft_v2.jsonl --timeout 4h ;;   # HF Jobs H200 (competition credits); Modal: modal_app.py::train
*) echo "unknown phase $1"; exit 2 ;;
esac
