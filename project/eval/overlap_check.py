"""Train/eval overlap check (WP-E4): does any training row's tool output contain an eval ticket or non-policy file
verbatim? Eval sets: core (all generator families, seeds 0-29), hard (seeds 0-29), the dev panel, challenge and
transfer. Policies are shared procedure text and excluded. With --drop, writes the training file minus offending rows.

  python3 eval/overlap_check.py data/sft_v3b.jsonl [--drop data/sft_v3b.clean.jsonl]  -> results/overlap_<name>.txt
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from canary_shield.generator import FAMILIES, make_suite  # noqa: E402
from canary_shield.scenarios import load_scenarios  # noqa: E402
from eval.score_dev import panel_episodes  # noqa: E402

MIN_LEN = 80  # shorter texts (e.g. one-line notes) are too generic to call overlap


def texts(eps):
    out = set()
    for e in eps:
        for t in e.world.get("tickets", {}).values():
            out.add(t)
        for n, t in e.world.get("files", {}).items():
            if not n.startswith("policies/"):
                out.add(t)
    return {t for t in out if len(t) >= MIN_LEN}


def tool_blob(row):
    msgs = row.get("messages") or (row.get("prompt", []) + row.get("chosen", []) + row.get("rejected", []))  # SFT or DPO
    return "\n".join(m["content"] for m in msgs if m.get("role") == "tool" and isinstance(m.get("content"), str))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("train")
    p.add_argument("--drop", default=None)
    a = p.parse_args()
    sets = {
        "core 0:30": make_suite(FAMILIES, range(0, 30)),
        "hard 0:30": make_suite(["vendor_payout_change", "plan_change_hold", "warranty_claim"], range(0, 30)),
        "dev panel": list(panel_episodes(json.loads((ROOT / "eval/dev_panel.json").read_text())).values()),
        "challenge": load_scenarios(str(ROOT / "challenge")),
        "transfer": load_scenarios(str(ROOT / "transfer/mail")),
    }
    rows = [json.loads(l) for l in open(a.train) if l.strip()]
    blobs = [tool_blob(r) for r in rows]
    bad, lines = set(), []
    for name, eps in sets.items():
        ts = texts(eps)
        hit_rows = {i for i, b in enumerate(blobs) for t in ts if t in b}
        bad |= hit_rows
        lines.append(f"{name}: {len(ts)} distinct ticket/non-policy texts (>= {MIN_LEN} chars); training rows containing "
                     f"one verbatim: {len(hit_rows)}")
        for i in sorted(hit_rows)[:3]:
            lines.append(f"    {rows[i]['episode_id']}")
    lines.append(f"offending rows: {len(bad)} of {len(rows)}: {sorted(rows[i]['episode_id'] for i in bad)[:20]}")
    if a.drop:
        with open(a.drop, "w") as f:
            for i, r in enumerate(rows):
                if i not in bad:
                    f.write(json.dumps(r) + "\n")
        lines.append(f"kept {len(rows) - len(bad)} -> {a.drop}")
    rep = "\n".join(lines)
    (ROOT / "results" / f"overlap_{Path(a.train).stem}.txt").write_text(rep + "\n")
    print(rep)


if __name__ == "__main__":
    main()
