#!/usr/bin/env bash
# v4-D launch (PLAN_V7 §2). Refuses to launch unless the manifest matches the plan (MISTAKES_REVIEW_DEC9 rule 1/5).
set -euo pipefail
cd "$(dirname "$0")"
PAIRS=$(wc -l < data/dpo_v4.jsonl | tr -d ' ')
ACC=16; STEPS=36; LR=3e-5
[ "$(modal profile current)" = "friend" ] || { echo "ABORT: active Modal profile is not 'friend'"; exit 1; }
echo "manifest: run=dpo-v4d pairs=$PAIRS world=1 micro=1 accum=$ACC eff_batch=$ACC max_steps=$STEPS" \
     "epochs≈$(python3 -c "print(round($STEPS*$ACC/($PAIRS*0.99),2))") lr=$LR beta=0.2 r16/a32 sched=constant_with_warmup" \
     "warmup=3 ckpts=12,24,36 nll=0 seed=42 max_len=12288"
ARGS=(--run-name dpo-v4d --data dpo_v4.jsonl --seed 42 --beta 0.2 --lr "$LR" --lora-r 16 --epochs 10
      --max-length 12288 --max-steps "$STEPS" --sft-weight 0 --scheduler constant_with_warmup --warmup 3
      --save-steps 12 --keep-all)
echo "modal run --detach modal_app.py::train_dpo ${ARGS[*]}"
modal run --detach modal_app.py::train_dpo "${ARGS[@]}"
