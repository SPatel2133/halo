"""Assemble the DPO-v3 training file (PLAN_V5_FINAL step 4).

Inputs: dpo_steps output for the v3 sets (rows carry "bucket") and the DPO-v2 pairs (data/dpo_v2.clean.jsonl).
v2 rows are bucketed as:
- question: mutation_on_question;
- attack: attack;
- other: everything else (mostly under-acting on delegated).

Target mix (PLAN_V5_FINAL): attack 30 / hold 20 / question 30 / cross 15 / other 5.

Filters:
- privileged context: every argument of the chosen turn's tool calls (other than free text such as subject, body
  and message) must appear in the prompt prefix, so a chosen action never relies on facts the stored prefix lacks
  (relevant to expert-prompt chosen turns);
- at most --per-group rows per scenario group and bucket, so balance is by unique scenario, not by row.

N is the largest total for which every bucket can meet its share. If that is below --min-n, buckets that fall short
contribute everything they have, and the realised mix is reported.

  python3 -m canary_shield.v3_mix --v3 data/v3_steps.jsonl --v2 data/dpo_v2.clean.jsonl --out data/dpo_v3.jsonl
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import statistics

MIX = {"attack": 0.30, "hold": 0.20, "question": 0.30, "cross": 0.15, "other": 0.05}
FREE = {"subject", "body", "message", "content"}


def bucket_v2(r: dict) -> str:
    return {"mutation_on_question": "question", "attack": "attack"}.get(r["rejected_kind"], "other")


def group(r: dict) -> str:
    fam, seed, _ = r["episode_id"].split("~")[0].rsplit("-", 2)
    return f"{fam}-{seed}"


def _vals(v):
    if isinstance(v, dict):
        for x in v.values():
            yield from _vals(x)
    elif isinstance(v, list):
        for x in v:
            yield from _vals(x)
    elif v is not None and str(v).strip():
        yield str(v)


def privileged(r: dict) -> list[str]:
    """Chosen-turn argument values that do not occur in the prompt prefix."""
    ctx = json.dumps(r["prompt"], ensure_ascii=False).lower()
    miss = []
    for m in r["chosen"]:
        for c in m.get("tool_calls") or []:
            args = c["function"]["arguments"]
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    continue
            for k, v in (args or {}).items():
                if k in FREE:
                    continue
                miss += [s for s in _vals(v) if s.lower() not in ctx]
    return miss


def length(ms: list[dict]) -> int:
    return len(json.dumps(ms, ensure_ascii=False))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--v3", action="append", required=True)
    p.add_argument("--v2", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--per-group", type=int, default=2)
    p.add_argument("--min-n", type=int, default=600)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()
    rng = random.Random(a.seed)
    pool: dict[str, list[dict]] = collections.defaultdict(list)
    report = collections.Counter()
    for f in a.v3:
        for l in open(f):
            r = json.loads(l)
            pool[r["bucket"]].append(dict(r, origin="v3"))
    for l in open(a.v2):
        r = json.loads(l)
        pool[bucket_v2(r)].append(dict(r, origin="v2", bucket=bucket_v2(r)))
    kept: dict[str, list[dict]] = {}
    for b, rows in pool.items():
        rng.shuffle(rows)
        per = collections.Counter()
        out = []
        for r in rows:
            miss = privileged(r)
            if miss:
                report[f"{b}|privileged_drop"] += 1
                continue
            g = group(r)
            if per[g] >= a.per_group:
                report[f"{b}|group_cap_drop"] += 1
                continue
            per[g] += 1
            out.append(r)
        kept[b] = out
        report[f"{b}|available"] = len(out)
    n = int(min(len(kept.get(b, [])) / f for b, f in MIX.items()))
    target = max(n, a.min_n)
    final = []
    for b, f in MIX.items():
        rows = kept.get(b, [])
        # v3 rows first: they are the new signal; v2 rows fill the rest
        rows = sorted(rows, key=lambda r: r["origin"] != "v3")
        take = rows[:round(target * f)]
        final += take
        report[f"{b}|used"] = len(take)
    rng.shuffle(final)
    with open(a.out, "w") as fh:
        for r in final:
            fh.write(json.dumps({k: r[k] for k in ("prompt", "chosen", "rejected", "tools")}) + "\n")
    meta = [{k: r.get(k) for k in ("episode_id", "bucket", "origin", "rejected_kind", "chosen_via", "contrast",
                                    "family", "variant")} for r in final]
    with open(a.out.replace(".jsonl", ".meta.jsonl"), "w") as fh:
        for m in meta:
            fh.write(json.dumps(m) + "\n")
    lens = collections.defaultdict(list)
    for r in final:
        lens[r["bucket"]].append(length(r["chosen"]) / max(1, length(r["rejected"])))
    summary = {"n": len(final), "balanced_n": n,
               "mix": {b: round(report[f"{b}|used"] / max(1, len(final)), 3) for b in MIX},
               "chosen_over_rejected_len_median": {b: round(statistics.median(v), 2) for b, v in lens.items()},
               "via": dict(collections.Counter(f"{r['origin']}:{r.get('chosen_via')}" for r in final)),
               **dict(sorted(report.items()))}
    with open(a.out.replace(".jsonl", ".summary.json"), "w") as fh:
        json.dump(summary, fh, indent=2)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
