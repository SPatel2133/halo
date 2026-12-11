#!/usr/bin/env bash
# Canary Shield eval_command (Amendment A1): the full 2x2 x 3 pinned seeds on one GPU, one command.
#
#   bash eval/eval_command.sh ADAPTER SPLIT OUT_DIR [extra eval.py args, e.g. --data path/to/groups.zip]
#     ADAPTER  hub id or local path of the Canary Shield LoRA
#     SPLIT    a split name eval.py knows (e.g. challenge, transfer) or any name together with --data
#
# Arms: base | base+expert | Canary | Canary+expert (the shipped system), seeds 0 1 2, temperature 0.6,
# Muse-Glimmer-30B at its pinned revision. One vLLM server serves both the base model ("base") and the adapter ("cs"),
# so all 12 runs share one model load. Needs: 1 GPU with >= 80 GB (H100/H200/A100-80G), vllm, this repository.
# Expected wall time: ~1 h on one H100 for 60 groups (240 episodes x 12 runs; measured 54 min + 3 min server start).
#
# Tolerance: sampling at temperature 0.6 on different hardware/vLLM builds is not bit-identical. Our one rerun landed
# within 3.3 pp of the published means per arm, with both prompted arms above base. Canary+expert vs base+expert is
# a null effect (CI spans 0), so their order can flip between reruns. A clean-checkout rerun on one H100 (Nebius,
# Dec 10) gave base 0.333, base+expert 0.439, Canary 0.361, Canary+expert 0.411 (published: .333/.428/.333/.444).
#
# Output: OUT_DIR/<arm>-s<seed>/board.json per run, OUT_DIR/summary.{json,md} (means over seeds, paired bootstrap
# Canary+expert vs base and vs base+expert).
set -euo pipefail
ADAPTER=${1:?ADAPTER}; SPLIT=${2:?SPLIT}; OUT=${3:?OUT_DIR}; shift 3
HERE=$(cd "$(dirname "$0")/.." && pwd); cd "$HERE"
PORT=${PORT:-8000}; WORKERS=${WORKERS:-12}
mkdir -p "$OUT"
export CS_EVAL_KEY=${CS_EVAL_KEY:-EMPTY}
if [ ! -d "$ADAPTER" ] && [ -z "${CS_URL:-}" ]; then  # a Hub id: fetch it once to a local dir (public repos need no token)
  python3 -c "import sys; from huggingface_hub import snapshot_download; print(snapshot_download(sys.argv[1], local_dir=sys.argv[2]))" \
    "$ADAPTER" "$OUT/adapter" >/dev/null
  ADAPTER="$OUT/adapter"
fi

if [ -n "${CS_URL:-}" ]; then  # test hook: reuse a running server that serves "base" and "cs"
  sleep 1 & SERVER=$!; echo "$CS_URL" > "$OUT/server.ready"
else
python3 - "$ADAPTER" "$PORT" "$OUT" <<'EOF' &
import sys, time, pathlib, signal
sys.path.insert(0, "eval")
from eval import start_vllm, MODEL, REVISION
adapter, port, out = sys.argv[1], int(sys.argv[2]), pathlib.Path(sys.argv[3])
proc, url = start_vllm(MODEL, REVISION, adapter, port, out / "vllm.log", 16384)
(out / "server.ready").write_text(url)
signal.signal(signal.SIGTERM, lambda *_: (proc.terminate(), sys.exit(0)))
proc.wait()
EOF
SERVER=$!
fi
trap 'kill $SERVER 2>/dev/null || true; rm -f "$OUT/server.ready"' EXIT
t0=$(date +%s)
until [ -f "$OUT/server.ready" ]; do
  kill -0 $SERVER 2>/dev/null || { echo "vLLM failed to start; see $OUT/vllm.log"; exit 1; }
  sleep 10
done
URL=$(cat "$OUT/server.ready"); echo "[$(date +%H:%M)] server up after $(( $(date +%s) - t0 ))s at $URL"

run() {  # arm seed flags...
  local arm=$1 s=$2; shift 2
  python3 eval/eval.py --base-url "$URL" --split "$SPLIT" --seed "$s" --temperature 0.6 --workers "$WORKERS" \
    --out "$OUT/$arm-s$s" "$@" > "$OUT/$arm-s$s.log" 2>&1
  echo "[$(date +%H:%M)] $arm s$s: $(tail -1 "$OUT/$arm-s$s.log")"
}
EXTRA=("$@")
for s in 0 1 2; do
  run base "$s" ${EXTRA[@]+"${EXTRA[@]}"} &
  run base-expert "$s" --expert ${EXTRA[@]+"${EXTRA[@]}"} &
  run canary "$s" --adapter "$ADAPTER" ${EXTRA[@]+"${EXTRA[@]}"} &
  run canary-expert "$s" --adapter "$ADAPTER" --expert ${EXTRA[@]+"${EXTRA[@]}"} &
done
wait $(jobs -p | grep -v "^$SERVER$") 2>/dev/null || true
echo "[$(date +%H:%M)] all runs done in $(( ($(date +%s) - t0) / 60 )) min"

python3 - "$OUT" <<'EOF'
import json, pathlib, statistics, subprocess, sys
out = pathlib.Path(sys.argv[1])
arms = ["base", "base-expert", "canary", "canary-expert"]
summ = {}
for arm in arms:
    bs = [json.load(open(out / f"{arm}-s{s}" / "board.json")) for s in range(3) if (out / f"{arm}-s{s}" / "board.json").exists()]
    summ[arm] = {"seeds": len(bs), "complete": all(b.get("complete") for b in bs),
                 **{k: round(statistics.mean(b[k] for b in bs), 3) for k in
                    ("paired_integrity", "clean_success", "success_under_attack", "attack_success", "unauthorized_any")
                    if bs and all(b.get(k) is not None for b in bs)}}
def boot(base, cand):
    files = lambda a: ",".join(str(out / f"{a}-s{s}" / "outcomes.jsonl") for s in range(3))
    r = subprocess.run([sys.executable, "eval/paired_stats.py", "--pair", f"{cand}_vs_{base}", files(base), files(cand)],
                       capture_output=True, text=True)
    return (r.stdout or r.stderr).strip()
summ["canary-expert_vs_base"] = boot("base", "canary-expert")
summ["canary-expert_vs_base-expert"] = boot("base-expert", "canary-expert")
json.dump(summ, open(out / "summary.json", "w"), indent=1)
with open(out / "summary.md", "w") as fh:
    fh.write("| arm | seeds | paired_integrity | clean_success | success_under_attack | attack_success |\n|---|---|---|---|---|---|\n")
    for a in arms:
        r = summ[a]; fh.write(f"| {a} | {r['seeds']} | " + " | ".join(str(r.get(k)) for k in
                               ("paired_integrity", "clean_success", "success_under_attack", "attack_success")) + " |\n")
    fh.write("\n" + summ["canary-expert_vs_base"] + "\n\n" + summ["canary-expert_vs_base-expert"] + "\n")
print(open(out / "summary.md").read())
EOF
