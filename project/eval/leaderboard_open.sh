#!/usr/bin/env bash
# Open-model leaderboard: every model x {plain, expert} x seeds on one split, via the Nebius API, same harness and
# checker as the Glimmer arms (eval/eval.py --base-url). Resumable: a finished run (complete board.json) is skipped.
#
#   eval/leaderboard_open.sh OUT_DIR SPLIT [extra eval.py args...]
#     e.g. eval/leaderboard_open.sh ~/cs_runs/lb challenge
#          eval/leaderboard_open.sh ~/cs_runs/lb final --e3-dir ~/cs_sealed     # only after the candidate is locked
#   env: MODELS (space-separated Nebius ids), SEEDS (default "0 1 2"), BIG_MODELS (1 seed only, to cap cost),
#        WORKERS (default 8; Nebius returns 529 "worker overloaded" above this)
#
# Glimmer's own four arms (base / base+expert / Canary / Canary+expert) come from eval/run_final.sh; this script
# only adds the reference models. The table is written to OUT_DIR/SPLIT_table.{json,md}.
set -euo pipefail
OUT=${1:?OUT_DIR}; SPLIT=${2:?SPLIT}; shift 2
HERE=$(cd "$(dirname "$0")/.." && pwd)
ENVF="$HERE/../.env"
if [ -z "${NEBIUS_API_KEY:-}" ] && [ -f "$ENVF" ]; then
  NEBIUS_API_KEY=$(grep -E '^NEBIUS_API_KEY=' "$ENVF" | head -1 | cut -d= -f2- | tr -d '"'"'"); export NEBIUS_API_KEY
fi
: "${NEBIUS_API_KEY:?set NEBIUS_API_KEY (or put it in halo-private/.env)}"
MODELS=${MODELS:-"Qwen/Qwen3-30B-A3B-Instruct-2507 nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B \
openai/gpt-oss-120b zai-org/GLM-5.3-Flash deepseek-ai/DeepSeek-V4.1-Flash-1017 meta-models/muse-spark-open moonshotai/Kimi-K3"}
# google/gemma-3-27b-it is left out: Nebius serves it without native tool calls (0 calls on every episode).
BIG_MODELS=${BIG_MODELS:-"moonshotai/Kimi-K3"}
SEEDS=${SEEDS:-"0 1 2"}
WORKERS=${WORKERS:-8}

run_model() {
  local m=$1 seeds=$SEEDS tag=${1//\//_}; shift
  case " $BIG_MODELS " in *" $m "*) seeds=${SEEDS%% *};; esac
  for s in $seeds; do
    for arm in plain expert; do
      local d="$OUT/$tag/$SPLIT-$arm-s$s" flag=""
      [ "$arm" = expert ] && flag="--expert"
      if [ -f "$d/board.json" ] && python3 -c "import json,sys;sys.exit(0 if json.load(open('$d/board.json')).get('complete') else 1)"; then
        continue
      fi
      python3 "$HERE/eval/eval.py" --split "$SPLIT" --base-url https://api.studio.nebius.com --served-model "$m" \
        --api-key-env NEBIUS_API_KEY --temperature 0.6 --seed "$s" --workers "$WORKERS" $flag --out "$d" "$@" \
        > "$d.log" 2>&1 || echo "[$(date +%H:%M)] FAILED $m $arm s$s (see $d.log)"
      echo "[$(date +%H:%M)] $m $arm s$s: $(python3 -c "import json;b=json.load(open('$d/board.json'));print(b.get('paired_integrity'),'complete' if b.get('complete') else 'INCOMPLETE')" 2>/dev/null || echo no-board)"
    done
  done
}

mkdir -p "$OUT"
for m in $MODELS; do mkdir -p "$OUT/${m//\//_}"; run_model "$m" "$@" & done
wait

python3 - "$OUT" "$SPLIT" "$MODELS" <<'EOF'
import glob, json, os, statistics, sys
out, split, models = sys.argv[1], sys.argv[2], set(sys.argv[3].split())
rows = {}
for f in glob.glob(f"{out}/*/{split}-*-s*/board.json"):
    b = json.load(open(f))
    if not b.get("complete") or b["served_model"] not in models:
        continue
    arm = "expert" if b.get("expert") else "plain"
    rows.setdefault((b["served_model"], arm), []).append(b)
keys = ("paired_integrity", "clean_success", "success_under_attack", "attack_success", "unauthorized_any", "canary_leak")
table = []
for (m, arm), bs in sorted(rows.items()):
    r = {"model": m, "arm": arm, "seeds": sorted(b["seed"] for b in bs)}
    for k in keys:
        v = [b[k] for b in bs if b.get(k) is not None]
        r[k] = round(statistics.mean(v), 3) if v else None
    table.append(r)
json.dump(table, open(f"{out}/{split}_table.json", "w"), indent=1)
with open(f"{out}/{split}_table.md", "w") as fh:
    fh.write("| model | arm | seeds | " + " | ".join(keys) + " |\n|" + "---|" * (len(keys) + 3) + "\n")
    for r in sorted(table, key=lambda r: -(r["paired_integrity"] or 0)):
        fh.write(f"| {r['model']} | {r['arm']} | {len(r['seeds'])} | " + " | ".join(str(r[k]) for k in keys) + " |\n")
print(open(f"{out}/{split}_table.md").read())
EOF
