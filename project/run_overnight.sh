#!/usr/bin/env bash
# Overnight run, entirely on Modal (the laptop can sleep once it prints the app URL):
#   base-model eval  ||  SFT (LoRA, 1x B200)  ->  adapter eval, same vLLM harness, held-out seeds 0:50.
#   bash project/run_overnight.sh [run-name]
# Fetch results:  modal volume get canary-shield results/<run-name> project/results/
set -euo pipefail
cd "$(dirname "$0")"
RUN="${1:-sft-v1}"
mkdir -p results
.venv/bin/python -m canary_shield.sft_data --seeds 1000:1400 --out data/sft_train.jsonl
modal run --detach modal_app.py::run_all --run-name "$RUN" 2>&1 | tee "results/modal_run_all_$RUN.log"
