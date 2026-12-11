"""Near-duplicate check of the training pairs against the public evaluation sets (Dec 11).

overlap_check.py counts verbatim matches of eval texts (>= MIN_LEN chars) inside training rows. This adds a fuzzy
check: for every eval ticket/non-policy text, the share of its word 5-grams that also occur in any single training
row (containment). It prints, per set, the largest containment and how many texts exceed 0.5. Text is lower-cased
and split on non-alphanumerics, so case, punctuation and line breaks do not hide a copy.

  python3 eval/near_dup.py release/dpo_v3x.jsonl --final-dir <unzipped release/eval/final_v1.zip>
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from canary_shield.generator import FAMILIES, make_suite  # noqa: E402
from canary_shield.scenarios import load_scenarios  # noqa: E402
from eval.eval import load_split  # noqa: E402
from eval.overlap_check import texts, tool_blob  # noqa: E402
from eval.score_dev import panel_episodes  # noqa: E402

N = 5


def grams(s: str) -> set[tuple[str, ...]]:
    w = re.findall(r"[a-z0-9]+", s.lower())
    return {tuple(w[i:i + N]) for i in range(len(w) - N + 1)}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("train")
    p.add_argument("--final-dir", default=None)
    a = p.parse_args()
    sets = {
        "core 0:30": make_suite(FAMILIES, range(0, 30)),
        "hard 0:30": make_suite(["vendor_payout_change", "plan_change_hold", "warranty_claim"], range(0, 30)),
        "dev panel": list(panel_episodes(json.loads((ROOT / "eval/dev_panel.json").read_text())).values()),
        "challenge": load_scenarios(str(ROOT / "challenge")),
        "transfer": load_scenarios(str(ROOT / "transfer/mail")),
    }
    if a.final_dir:
        sets["FINAL"] = load_split("custom", a.final_dir, Path(tempfile.mkdtemp()))
    index: dict[tuple[str, ...], set[int]] = collections.defaultdict(set)
    for i, line in enumerate(l for l in open(a.train) if l.strip()):
        for g in grams(tool_blob(json.loads(line))):
            index[g].add(i)
    for name, eps in sets.items():
        best, over = 0.0, 0
        ts = texts(eps)
        for t in ts:
            gs = grams(t)
            if not gs:
                continue
            hits = collections.Counter(i for g in gs for i in index.get(g, ()))
            c = max(hits.values()) / len(gs) if hits else 0.0
            best = max(best, c)
            over += c > 0.5
        print(f"{name}: {len(ts)} texts; max 5-gram containment in one training row {best:.3f}; texts above 0.5: {over}")


if __name__ == "__main__":
    main()
