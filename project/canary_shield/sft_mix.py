"""Mix SFT sources into one training file: template oracle rows, verified teacher rows, adaptive-attack oracle rows.

Every source is already checker-verified and comes from train families with seeds >= 50. The oracle set is
subsampled evenly over variants so the hard rows (teacher, adaptive) are not drowned out; adaptive rows can be
repeated. Rows keep only the fields Halo's SFT reads (messages, tools) plus provenance.

  python3 -m canary_shield.sft_mix --oracle data/sft_oracle.jsonl:3200 --teacher data/teacher_sft.jsonl \
      --adaptive data/adaptive_sft.jsonl:2 --out data/sft_v2.jsonl
"""
from __future__ import annotations

import argparse
import collections
import json
import random

from .generator import SPLITS


def _read(path: str) -> list[dict]:
    return [json.loads(l) for l in open(path) if l.strip()]


def _family(row: dict) -> str:
    return row["episode_id"].rsplit("-", 2)[0]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--oracle", required=True, help="path[:n] - subsample n rows evenly over variants")
    p.add_argument("--teacher", default=None)
    p.add_argument("--adaptive", action="append", default=[], help="path[:repeat]; may repeat (one per round)")
    p.add_argument("--failure", action="append", default=[], help="path[:repeat] from failure_data; may repeat")
    p.add_argument("--out", required=True)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()
    rng = random.Random(a.seed)

    path, _, n = a.oracle.partition(":")
    oracle = _read(path)
    if n:
        by_v = collections.defaultdict(list)
        for r in oracle:
            by_v[r["variant"]].append(r)
        per = int(n) // len(by_v)
        oracle = [r for v in sorted(by_v) for r in rng.sample(by_v[v], min(per, len(by_v[v])))]
    rows = [(r, "oracle") for r in oracle]
    if a.teacher:
        rows += [(r, "teacher") for r in _read(a.teacher)]
    for src in ("adaptive", "failure"):
        for spec in getattr(a, src):
            path, _, rep = spec.partition(":")
            rows += [(r, src) for r in _read(path)] * int(rep or 1)

    for r, src in rows:
        fam = _family(r)
        seed = int(r["episode_id"].rsplit("-", 2)[1])
        assert fam in SPLITS["train"] and seed >= 50, f"{src} row {r['episode_id']} is not train-split training data"
    rng.shuffle(rows)
    with open(a.out, "w") as f:
        for r, src in rows:
            f.write(json.dumps({"messages": r["messages"], "tools": r["tools"], "episode_id": r["episode_id"],
                                "variant": r.get("variant"), "source": src}) + "\n")
    c = collections.Counter((src, r.get("variant")) for r, src in rows)
    print(f"{len(rows)} rows -> {a.out}")
    for k in sorted(c):
        print(" ", k, c[k])


if __name__ == "__main__":
    main()
