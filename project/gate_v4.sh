#!/usr/bin/env bash
# PLAN_V7 §4 one-shot gate: serve ONE challenger checkpoint on the friend's Modal (tunnel), score DEVMAIL+expert and
# tx2hold+expert x 3 seeds locally (same flags as the incumbent's results), at most 4 evals in flight; then stop the
# server. Aggregates only; DEVMAIL failures are never read.
#   bash gate_v4.sh dpo-v4d/checkpoint-24 v4d-c24
set -euo pipefail
cd "$(dirname "$0")"
CK=${1:?checkpoint path under ckpt/}; RUN=${2:?result name}
[ "$(modal profile current)" = "friend" ] || { echo "ABORT: Modal profile is not 'friend'"; exit 1; }
KF=/private/tmp/claude-501/s/956074836100/scratchpad/.gkey_$RUN   # per-run key, mode 600, never printed
[ "${REUSE:-0}" = 1 ] && [ -f "$KF" ] || { umask 077; python3 -c "import secrets;print('k'+secrets.token_hex(20))" > "$KF"; }
export GKEY=$(cat "$KF")
SK="gate-$RUN"
[ "${REUSE:-0}" = 1 ] || modal run --detach modal_app.py::serve --run-name "$CK" --api-key "$GKEY" --key "$SK" --max-minutes 170 \
  > "/private/tmp/claude-501/s/956074836100/scratchpad/serve_$RUN.log" 2>&1 &
URL=""
for _ in $(seq 1 120); do
  URL=$(grep -o 'serving at https://[^ ]*' "/private/tmp/claude-501/s/956074836100/scratchpad/serve_$RUN.log" 2>/dev/null | tail -1 | cut -d' ' -f3 || true)
  [ -n "$URL" ] && curl -sf -H "Authorization: Bearer $GKEY" "$URL/v1/models" | grep -q '"cs"' && break
  URL=""; sleep 15
done
[ -n "$URL" ] || { echo "ABORT: server never came up"; exit 1; }
echo "[$(date +%H:%M)] server up"
OUT=/private/tmp/claude-501/s/956074836100/scratchpad/gate/$RUN; mkdir -p "$OUT"
ev () { local split=$1 sd=$2; local O="$OUT/$split-s$sd"
  python3 eval/eval.py --base-url "$URL" --api-key-env GKEY --served-model cs --expert --seed "$sd" \
    --temperature 0.6 --split "$split" --out "$O" --workers 12 > "$O.log" 2>&1 || echo "FAIL $split s$sd"
  cp "$O/board.json" "results/$split/$RUN-expert-s$sd.json" 2>/dev/null || true
  cp "$O/outcomes.jsonl" "results/$split/$RUN-expert-s$sd.outcomes.jsonl" 2>/dev/null || true
  echo "[$(date +%H:%M)] done $split s$sd"; }
# 4 in flight max: wave 1 = devmail s0,s1 + tx2hold s0,s1; wave 2 = devmail s2 + tx2hold s2
( ev devmail 0 ) & ( ev devmail 1 ) & ( ev tx2hold 0 ) & ( ev tx2hold 1 ) & wait
( ev devmail 2 ) & ( ev tx2hold 2 ) & wait
APP=$(grep -o "ap-[A-Za-z0-9]*" "/private/tmp/claude-501/s/956074836100/scratchpad/serve_$RUN.log" | head -1); modal app stop -y "$APP" >/dev/null 2>&1 || true   # stop the serving app (no idle GPU)
echo "[$(date +%H:%M)] GATE_DONE $RUN"
