#!/usr/bin/env bash
# v3b data: (1) mine attacker passages vs base Glimmer with an Apache-2.0 Nebius attacker (no Mistral, no exemplars),
# (2) regenerate review_routing rows (approver rename) for seeds 5000-5099, (3) base-Glimmer verified rows on the
# mined passages, (4) combine + mix. Training is started by hand after the overlap check.
set -u
cd "/Users/satyam/Documents/Claude Code/halo-private"; set -a; . ./.env >/dev/null 2>&1; set +a; cd project
export VLLM_KEY="$HF_TOKEN"
U=$(cat results/hf_serve_base.url)/v1
FAMS=review_routing,refund,email_change,shipping_address_change
echo "[$(date +%H:%M)] mining"
python3 -m canary_shield.adaptive --target "url:$U:base" --attacker nebius:openai/gpt-oss-120b --tactics \
  --families $FAMS --seeds 6000:6025 --variants injected,injected_obs --k 4 --max-usd 4 --workers 16 \
  --out data/v3b_attacks.jsonl 2>&1 | tail -3
echo "[$(date +%H:%M)] review_routing regen"
python3 -m canary_shield.selfdistill --url "$U" --families review_routing --seeds 5000:5100 --out data/v3b_rr_raw.jsonl 2>&1 | tail -1
echo "[$(date +%H:%M)] attack rows"
python3 -m canary_shield.selfdistill --url "$U" --attacks data/v3b_attacks.jsonl --seeds 6000:6025 --out data/v3b_atk_raw.jsonl 2>&1 | tail -1
echo "[$(date +%H:%M)] combine"
python3 - <<'PY'
import json
rows=[l for l in open("data/v3a_raw.jsonl") if not json.loads(l)["episode_id"].startswith("review_routing-")]
rows+=open("data/v3b_rr_raw.jsonl").readlines()+open("data/v3b_atk_raw.jsonl").readlines()
open("data/v3b_raw.jsonl","w").writelines(rows); print(len(rows),"raw rows")
PY
python3 -m canary_shield.selfdistill mix data/v3b_raw.jsonl --attack-share 0.5 --out data/sft_v3b.jsonl
echo "[$(date +%H:%M)] done"
