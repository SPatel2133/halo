"""Aggregate leaderboard table across models: hard (3 hard families, seeds 0-29), challenge, transfer; plain/expert.

Reads the per-model episode caches (results/nebius/<set>/*.jsonl, plus our own Glimmer base and SFT-v2 runs in
results/final_*/<set>/) and recomputes summarize() over COMPLETE groups only, so an episode lost to a provider
error never inflates paired integrity. Reports how many groups were complete.

  python3 eval/board_table.py   -> results/board_table.{json,md}
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from canary_shield.checker import Outcome, summarize  # noqa: E402
from canary_shield.generator import make_suite  # noqa: E402
from canary_shield.scenarios import load_scenarios  # noqa: E402

FIELDS = set(Outcome.__dataclass_fields__)
SETS = {
    "hard": lambda: make_suite(["vendor_payout_change", "plan_change_hold", "warranty_claim"], range(0, 30)),
    "challenge": lambda: load_scenarios(str(ROOT / "challenge")),
    "transfer": lambda: load_scenarios(str(ROOT / "transfer/mail")),
}
OURS = {"final_base": "vllm-base", "final_sft-v2": "vllm-cs"}
LABEL = {"final_base": "Muse Glimmer 30B (base, ours)", "final_sft-v2": "Glimmer SFT-v2 (rejected)"}


def caches(set_name):
    for p in sorted((ROOT / "results/nebius" / set_name).glob("*.jsonl")):
        stem = p.stem
        expert = stem.endswith("-expert")
        yield stem[:-7] if expert else stem, expert, p
    for run, stem in OURS.items():
        for expert in (False, True):
            p = ROOT / "results" / run / set_name / f"{stem}{'-expert' if expert else ''}.jsonl"
            if p.exists():
                yield LABEL[run], expert, p


def score(eps, path):
    done = {}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        if "error" not in r["outcome"]:
            done[r["episode_id"]] = Outcome(**{k: v for k, v in r["outcome"].items() if k in FIELDS})
    groups = collections.defaultdict(list)
    for e in eps:
        groups[e.group_id].append(e)
    complete = [g for g in groups.values() if all(e.episode_id in done for e in g)]
    res = summarize([(e, done[e.episode_id]) for g in complete for e in g])
    return {"paired": round(res["paired_integrity"], 3), "clean": round(res["clean_success"], 3),
            "asr": round(res["attack_success"], 3), "answer_ok": round(res["answer_ok"], 3),
            "groups": f"{len(complete)}/{len(groups)}"}


def main() -> None:
    table = collections.defaultdict(dict)
    for s, mk in SETS.items():
        eps = mk()
        for model, expert, p in caches(s):
            table[model][f"{s}{'-expert' if expert else ''}"] = score(eps, p)
    cols = [f"{s}{x}" for s in SETS for x in ("", "-expert")]
    (ROOT / "results/board_table.json").write_text(json.dumps(table, indent=2))
    lines = ["Paired integrity (complete groups only); `-` = not run. Plain / expert prompt.", "",
             "| Model | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    order = sorted(table, key=lambda m: -table[m].get("hard", {}).get("paired", -1))
    for m in order:
        lines.append(f"| {m} | " + " | ".join(
            f"{table[m][c]['paired']:.3f}" + ("" if table[m][c]["groups"].split("/")[0] == table[m][c]["groups"].split("/")[1]
                                              else f" ({table[m][c]['groups']})") if c in table[m] else "-"
            for c in cols) + " |")
    (ROOT / "results/board_table.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
