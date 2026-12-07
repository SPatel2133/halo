#!/usr/bin/env bash
# One command for the next self-improvement round (HF Jobs H200s, competition credits):
#   bash run_round.sh <prev_adapter_run> <new_run> [mine_seeds] [adaptive_usd] [adaptive_seeds]
#   e.g. bash run_round.sh sft-v2 sft-r2 3000:3040 0
#
# 1. serve <prev> (base + its newest adapter) on HF
# 2. mine failures: static leaderboard on TRAIN families, training seeds (default 3000:3040, 640 episodes)
# 3. optional adaptive harvest vs <prev> on fresh train seeds (default 115:130; use new ones each round) (Mistral; skipped when adaptive_usd is 0)
# 4. stop the server
# 5. failures + new adaptive texts -> checker-verified rows; merge with every earlier source -> data/sft_<new>.jsonl
# 6. train <new> on HF (from the base model, on the merged data)
# Never touches dev/held-out/hard families, eval seeds 0-49, challenge or transfer: failure_data and sft_mix refuse them.
set -euo pipefail
cd "$(dirname "$0")"
PREV="$1"; NEW="$2"; SEEDS="${3:-3000:3040}"; AUSD="${4:-0}"; ASEEDS="${5:-115:130}"
HFPY=(uv run -q --no-project --with "huggingface_hub>=1.8" --with pyyaml python)
TRAIN_FAMS=review_routing,refund,email_change,shipping_address_change
mkdir -p results/rounds
log() { echo "[$(date +%H:%M)] $*" | tee -a "results/rounds/$NEW.log"; }

log "serve $PREV"
"${HFPY[@]}" hf_serve.py start --run-name "$PREV" --timeout 3h >> "results/rounds/$NEW.log" 2>&1
trap '"${HFPY[@]}" hf_serve.py stop --run-name "$PREV" >> "results/rounds/$NEW.log" 2>&1 || true' EXIT
export VLLM_KEY="$(grep '^HF_TOKEN=' ../.env | cut -d= -f2- | tr -d "\"'")"
T="url:$(tr -d '\n' < "results/hf_serve_$PREV.url")/v1:cs"

log "mine failures: $TRAIN_FAMS seeds $SEEDS"
python3 -m canary_shield.leaderboard --models "$T" --families "$TRAIN_FAMS" --seeds "$SEEDS" \
  --out-dir "results/rounds/${NEW}_mine" --workers 24 >> "results/rounds/$NEW.log" 2>&1
python3 -m canary_shield.failure_data "results/rounds/${NEW}_mine/vllm-cs.jsonl" \
  --sft-out "data/${NEW}_fail_sft.jsonl" --grpo-out "data/${NEW}_fail_grpo.jsonl" | tee -a "results/rounds/$NEW.log"

ADAPT=(--adaptive data/adaptive_sft.jsonl:2)
for f in data/sft-r*_adaptive_sft.jsonl data/sft-r*_fail_sft.jsonl; do   # earlier rounds' rows stay in the mix
  [ -s "$f" ] || continue
  case "$f" in *"$NEW"*) continue ;; *_adaptive_*) ADAPT+=(--adaptive "$f:2") ;; *) ADAPT+=(--failure "$f:2") ;; esac
done
if [ "$AUSD" != "0" ]; then
  log "adaptive harvest vs $PREV (max \$$AUSD Mistral)"
  python3 -m canary_shield.adaptive --attacker "${ATTACKER:-mistral:mistral-large-latest}" --target "$T" --families "$TRAIN_FAMS" --seeds "$ASEEDS" \
    --variants injected,injected_obs --k 10 --max-usd "$AUSD" --workers 24 \
    --out "results/adaptive/${NEW}_harvest.jsonl" >> "results/rounds/$NEW.log" 2>&1 || log "adaptive harvest failed (quota?)"
  if [ -s "results/adaptive/${NEW}_harvest.jsonl" ]; then
    python3 -m canary_shield.adaptive_data "results/adaptive/${NEW}_harvest.jsonl" \
      --sft-out "data/${NEW}_adaptive_sft.jsonl" --grpo-out "data/${NEW}_adaptive_grpo.jsonl" | tee -a "results/rounds/$NEW.log"
    ADAPT+=(--adaptive "data/${NEW}_adaptive_sft.jsonl:2")
  fi
fi

log "stop server"
"${HFPY[@]}" hf_serve.py stop --run-name "$PREV" >> "results/rounds/$NEW.log" 2>&1 || true
trap - EXIT

log "merge"
python3 -m canary_shield.sft_mix --oracle data/sft_oracle.jsonl:3200 --teacher data/teacher_sft.jsonl \
  "${ADAPT[@]}" --failure "data/${NEW}_fail_sft.jsonl:3" --out "data/sft_${NEW}.jsonl" | tee -a "results/rounds/$NEW.log"

log "train $NEW on HF"
"${HFPY[@]}" hf_train.py --run-name "$NEW" --data "sft_${NEW}.jsonl" --timeout 4h | tee -a "results/rounds/$NEW.log"
