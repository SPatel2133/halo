#!/usr/bin/env bash
# Pre-registered Blind run for the LOCKED system (LOCK.md): base, base+expert, adapter, adapter+expert, seed 0.
# Run once, by Satyam, in a terminal (the openssl prompt asks for the passphrase). The decrypted set exists only in a
# temp dir outside the repository and is deleted at the end. Needs a running server that serves "base" and "cs"
# (the locked adapter) and the env var holding its key:
#
#   bash project/eval/run_blind_locked.sh <server-url> <KEY_ENV_NAME>
set -euo pipefail
cd "$(dirname "$0")/.."
KEYENV=${2:?env var holding the server key}
URL=${1:-}
if [ -z "$URL" ]; then  # no URL given: wait for the server launcher to write it
  echo "waiting for the server (results/hf_serve_dpo-v3xa-s2.url)..."
  until [ -s results/hf_serve_dpo-v3xa-s2.url ]; do sleep 10; done
  URL=$(cat results/hf_serve_dpo-v3xa-s2.url); echo "server ready"
fi
ENC=sealed/blind_v1.sealed.tar.enc
T=$(mktemp -d /tmp/cs_blind.XXXXXX); trap 'rm -rf "$T"' EXIT
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in "$ENC" | tar -x -C "$T" blind_v1.zip
mkdir -p results/final_blind
for arm in base base-expert canary canary-expert; do
  M=base; [[ $arm == canary* ]] && M=cs; E=(); [[ $arm == *expert ]] && E=(--expert)
  python3 eval/eval.py --base-url "$URL" --api-key-env "$KEYENV" --served-model $M ${E[@]+"${E[@]}"} --seed 0 --temperature 0.6 \
      --split blind --data "$T/blind_v1.zip" --out "$T/out/$arm" --workers 12 | sed "s/^/$arm: /" &
done
wait
for arm in base base-expert canary canary-expert; do
  cp "$T/out/$arm/board.json" "results/final_blind/locked-$arm.json"
  cp "$T/out/$arm/outcomes.jsonl" "results/final_blind/locked-$arm.outcomes.jsonl"
done
echo "Blind done: results/final_blind/locked-*.json"
