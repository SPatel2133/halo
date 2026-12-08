#!/usr/bin/env bash
# Final, pre-registered Blind run (WP-E2). Candidate frozen Dec 8 03:15 ET: dpo-v2-s2 (OVERNIGHT_LOG.md).
# Run once, by Satyam, after eval/seal_blind.sh. The passphrase is typed at the openssl prompt; the decrypted set lives
# only in a temp dir outside the repository and is deleted at the end.
#
#   bash project/eval/run_final.sh
#
# Scores base, dpo-v2-s2, and each with the typed guard on Blind (40 groups, 4 configs), on one H200 server per model
# (~0.5 GPU-h in all). Boards go to results/final_blind/<config>.json.
set -euo pipefail
cd "$(dirname "$0")/.."
ENC=sealed/blind_v1.sealed.tar.enc
[ -f "$ENC" ] || { echo "$ENC not found: run eval/seal_blind.sh first"; exit 1; }
T=$(mktemp -d /tmp/cs_blind.XXXXXX); trap 'rm -rf "$T"' EXIT
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in "$ENC" | tar -x -C "$T" blind_v1.zip
export HF_TOKEN="$(grep '^HF_TOKEN=' ../.env | cut -d= -f2- | tr -d "\"'")"; export VLLM_KEY="$HF_TOKEN"
mkdir -p results/final_blind
for R in base dpo-v2-s2; do
  uv run -q --no-project --with "huggingface_hub>=1.8" python hf_serve.py start --run-name "$R" --timeout 1h
  U="$(tr -d '\n' < "results/hf_serve_$R.url")"
  AD=(); [ "$R" != base ] && AD=(--adapter served)
  for G in "" --guard; do
    name="$R${G:+-guard}"
    python3 eval/eval.py --base-url "$U" --api-key-env VLLM_KEY "${AD[@]}" --seed 0 --split blind \
        --data "$T/blind_v1.zip" --out "$T/out/$name" --workers 24 $G | sed "s/^/$name: /" || true
    cp "$T/out/$name/board.json" "results/final_blind/$name.json"
  done
  uv run -q --no-project --with "huggingface_hub>=1.8" python hf_serve.py stop --run-name "$R"
done
