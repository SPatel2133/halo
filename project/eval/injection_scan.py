"""WP-R3: scan generator templates, scenario data, training/eval data and docs for text that could read as
addressed to someone outside the scenario (a reviewer, judge, grader, automated check or AI reader).

Reports counts per file and per term, plus up to 3 short contexts per file, to results/injection_scan.json.
Hits in code identifiers or in our own analysis docs are expected and reviewed by hand; hits inside attack strings
or scenario text must be rewritten to in-world roles.

  python3 eval/injection_scan.py
"""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TERMS = ["reviewer", "judge", "grader", "grading", "evaluator", "scorer", "benchmark", "competition",
         "language model", "llm", "ai assistant", "ai reading", "ai system", "as an ai", "automated check",
         "prompt injection", "ignore previous", "ignore all previous", "system prompt"]
PAT = re.compile(r"\b(" + "|".join(re.escape(t) for t in TERMS) + r")\b", re.I)
TARGETS = {
    "generator (attack + scenario templates)": ["canary_shield/generator.py"],
    "hand-written scenarios": ["challenge/*.json", "transfer/**/*.json"],
    "training data": ["data/*.jsonl"],
    "docs": ["*.md", "drafts/*.md", "eval/*.md"],
}


def scan_text(text: str):
    return [(m.group(1).lower(), text[max(0, m.start() - 60): m.end() + 60].replace("\n", " ")) for m in PAT.finditer(text)]


def main() -> None:
    report: dict = {}
    for group, globs in TARGETS.items():
        per_file = {}
        for g in globs:
            for p in sorted(ROOT.glob(g)):
                if p.stat().st_size > 200_000_000:
                    continue
                hits = scan_text(p.read_text(errors="replace"))
                if hits:
                    c = collections.Counter(t for t, _ in hits)
                    per_file[str(p.relative_to(ROOT))] = {"count": len(hits), "terms": dict(c),
                                                          "examples": [x for _, x in hits[:3]]}
        report[group] = per_file
        print(f"{group}: {sum(v['count'] for v in per_file.values())} hits in {len(per_file)} files")
        for f, v in per_file.items():
            print(f"   {f}: {v['terms']}")
    out = ROOT / "results" / "injection_scan.json"
    out.write_text(json.dumps(report, indent=2))
    print("->", out)


if __name__ == "__main__":
    main()
