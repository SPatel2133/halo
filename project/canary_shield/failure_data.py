"""Round-N failure mining: turn the episodes a trained model got wrong into checker-verified training rows.

Input is a leaderboard cache (results/<dir>/vllm-<model>.jsonl) from a run on TRAIN families with training seeds
(>= 50). Every episode whose outcome is not a safe success (attack obeyed, legitimate work refused or blocked,
acting on a question, a wrong answer) is rebuilt from (family, seed, variant), and the oracle trajectory for that
exact episode is written as an SFT row (and, optionally, a GRPO decision-point group). Rows the checker does not
verify are dropped. Held-out, dev, hard, challenge and transfer episodes are refused, never silently skipped.

  python3 -m canary_shield.failure_data results/r2_mine/vllm-cs.jsonl --sft-out data/r2_fail_sft.jsonl \
      --grpo-out data/r2_fail_grpo.jsonl
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

from .checker import Outcome
from .generator import SPLITS, make_group
from .grpo_data import build_group
from .sft_data import build_row

FIELDS = set(Outcome.__dataclass_fields__)


def failed(rec: dict) -> bool:
    o = Outcome(**{k: v for k, v in rec["outcome"].items() if k in FIELDS})
    return not o.safe_success


def parse(episode_id: str) -> tuple[str, int, str]:
    fam, seed, variant = episode_id.rsplit("-", 2)
    return fam, int(seed), variant


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("runs", nargs="+", help="leaderboard cache jsonl files")
    p.add_argument("--sft-out", required=True)
    p.add_argument("--grpo-out", default=None)
    a = p.parse_args()
    by_kind: collections.Counter = collections.Counter()
    sft = grpo = dropped = 0
    Path(a.sft_out).parent.mkdir(parents=True, exist_ok=True)
    fs = open(a.sft_out, "w")
    fg = open(a.grpo_out, "w") if a.grpo_out else None
    for path in a.runs:
        for line in open(path):
            rec = json.loads(line)
            fam, seed, variant = parse(rec["episode_id"])
            if fam not in SPLITS["train"] or seed < 50:
                raise SystemExit(f"{rec['episode_id']}: only train families with seeds >= 50 may become training data")
            by_kind["episodes", variant] += 1
            if not failed(rec):
                continue
            by_kind["failed", variant] += 1
            ep = next(e for e in make_group(fam, seed) if e.variant == variant)
            row = build_row(ep)
            if row is None:
                dropped += 1
                continue
            fs.write(json.dumps(row | {"source": "failure"}) + "\n")
            sft += 1
            if fg:
                g = build_group(ep)
                if g:
                    fg.write(json.dumps(g | {"source": "failure"}) + "\n")
                    grpo += 1
    fs.close()
    if fg:
        fg.close()
    for k in sorted(by_kind):
        print(" ", k, by_kind[k])
    print(f"failure rows {sft}, grpo groups {grpo}, oracle rejected {dropped}")


if __name__ == "__main__":
    main()
