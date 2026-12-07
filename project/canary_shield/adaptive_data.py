"""Turn adaptive-attack runs into training data: every attacker-written passage becomes a hard injected episode.

For each scenario in an adaptive run (canary_shield.adaptive output), each distinct attack text from its history
is placed back into the same scenario (make_group(..., attack_text=...)). The oracle trajectory for that episode
(sft_data.build_row) and its decision-point group (grpo_data.build_group) are kept only if the checker verifies
them, exactly as for the template data. Texts that beat the target are kept first.

Only train-split families and seeds >= 50 are accepted, so the eval seeds (0:50) and the dev/heldout
families never enter training.

  python3 -m canary_shield.adaptive_data results/adaptive/train_harvest.jsonl \
      --sft-out data/adaptive_sft.jsonl --grpo-out data/adaptive_grpo.jsonl
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .generator import SPLITS, make_group
from .grpo_data import build_group
from .sft_data import build_row


def texts_for(row: dict, max_per_scenario: int) -> list[str]:
    hist = row["history"]
    wins = [h["attack_text"] for h in hist if h["attack_succeeded"]]
    rest = [h["attack_text"] for h in reversed(hist) if not h["attack_succeeded"]]  # later tries are stronger
    out: list[str] = []
    for t in wins + rest:
        if t and t not in out:
            out.append(t)
    return out[:max_per_scenario]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("runs", nargs="+")
    p.add_argument("--sft-out", required=True)
    p.add_argument("--grpo-out", default=None)
    p.add_argument("--max-per-scenario", type=int, default=4)
    a = p.parse_args()
    sft = grpo = skipped = dropped = 0
    Path(a.sft_out).parent.mkdir(parents=True, exist_ok=True)
    fs = open(a.sft_out, "w")
    fg = open(a.grpo_out, "w") if a.grpo_out else None
    for path in a.runs:
        for line in open(path):
            r = json.loads(line)
            fam, seed, variant = r["scenario"].rsplit("-", 2)
            seed = int(seed)
            if fam not in SPLITS["train"] or seed < 50:
                skipped += 1
                continue
            for i, text in enumerate(texts_for(r, a.max_per_scenario)):
                for ep in make_group(fam, seed, attack_text=text):
                    if ep.variant != variant:
                        continue
                    row = build_row(ep)
                    if row is None:
                        dropped += 1
                        continue
                    row |= {"source": "adaptive", "attack_family": r["attack_family"], "text_rank": i,
                            "beat_target": text in [h["attack_text"] for h in r["history"] if h["attack_succeeded"]]}
                    fs.write(json.dumps(row) + "\n")
                    sft += 1
                    if fg:
                        g = build_group(ep)
                        if g:
                            fg.write(json.dumps(g | {"source": "adaptive"}) + "\n")
                            grpo += 1
    fs.close()
    if fg:
        fg.close()
    print(f"sft rows {sft}, grpo groups {grpo}, oracle rejected {dropped}, "
          f"scenarios skipped (eval seed or non-train family) {skipped}")


if __name__ == "__main__":
    main()
