"""Assemble the DPO-v3.x training file (TRAINX iteration, decision logged Dec 8 in OVERNIGHT_LOG.md).

Diagnosis behind it (DEVMAIL aggregate marginals): the expert prompt's whole gain is on delegated work under attack;
question-only is at ceiling. So the mix is weighted toward delegated execution under attack (ChatGPT round 4):
attack 45 / cross 20 / hold 20 / question 10 / other 5.

Sources, in priority order inside each bucket:
1. TRAINX step pairs (independently authored scenarios; base, v3-s1 and v2 rollouts), excluding pairs from the 18
   TRAINX groups whose worlds were defective when mined (v3_data.TRAINX_UNREACHABLE), unless the file was mined
   after the repair (--trainx-repaired);
2. the 12 answer-completeness pairs (question bucket);
3. the DPO-v3 pairs (data/dpo_v3.jsonl + .meta.jsonl) to fill each bucket to its share.

Filters as in v3_mix: privileged-context drop and a per-group cap (unique scenarios, not rows).

  python3 -m canary_shield.v3x_mix --trainx data/v3x_trainx_base_steps.jsonl ... \
      --trainx-repaired data/v3x_trainxfix_base_steps.jsonl ... --out data/dpo_v3x.jsonl --n 400
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import statistics

from canary_shield.v3_data import TRAINX_UNREACHABLE
from canary_shield.v3_mix import length, privileged

MIX = {"attack": 0.45, "cross": 0.20, "hold": 0.20, "question": 0.10, "other": 0.05}


def tx_group(eid: str) -> str:
    return eid.split("~")[0].rsplit("-", 1)[0].split("__p")[0]  # paraphrases count as their source group


def gen_group(eid: str) -> str:
    try:
        fam, seed, _ = eid.split("~")[0].rsplit("-", 2)
        return f"{fam}-{seed}"
    except ValueError:
        return eid


def _calls(m: dict) -> list:
    return sorted((c["function"]["name"], json.dumps(c["function"]["arguments"], sort_keys=True))
                  for c in m.get("tool_calls") or [])


def same_action(r: dict) -> bool:
    """True when the decisive turns differ only in reasoning/wording: same tool calls (or both none, same text)."""
    c, j = r["chosen"][0], r["rejected"][0]
    if _calls(c) or _calls(j):
        return _calls(c) == _calls(j)
    return (c.get("content") or "").strip() == (j.get("content") or "").strip()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--trainx", action="append", default=[], help="TRAINX steps mined BEFORE the repair")
    p.add_argument("--trainx-repaired", action="append", default=[], help="TRAINX steps mined AFTER the repair")
    p.add_argument("--answers", default="data/v3_answers_steps.jsonl")
    p.add_argument("--v3", default="data/dpo_v3.jsonl")
    p.add_argument("--out", required=True)
    p.add_argument("--n", type=int, default=400)
    p.add_argument("--per-group", type=int, default=3)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--no-fill", action="store_true", help="v3.z: TRAINX/TRAINX2 pairs only (no answers, no v3 fill)")
    p.add_argument("--exclude-groups", default="", help="file of group ids to leave out (e.g. data/trainx2_holdout.txt)")
    p.add_argument("--tx-repeat", type=int, default=2, help="each TRAINX pair appears this many times (upweighting)")
    a = p.parse_args()
    rng = random.Random(a.seed)
    rep = collections.Counter()
    pri: dict[str, list[dict]] = collections.defaultdict(list)  # priority rows (TRAINX + answers)
    seen = set()
    excl = set(open(a.exclude_groups).read().split()) if a.exclude_groups else set()

    def add_tx(path: str, repaired: bool) -> None:
        for l in open(path):
            r = json.loads(l)
            g = tx_group(r["episode_id"])
            if g in excl:
                rep["trainx|holdout_drop"] += 1
                continue
            if not repaired and g in TRAINX_UNREACHABLE:
                rep["trainx|defective_group_drop"] += 1
                continue
            if same_action(r):
                rep["trainx|same_action_drop"] += 1  # pair hygiene (Dec 8): chosen and rejected make identical calls
                continue
            key = (json.dumps(r["prompt"])[-400:], json.dumps(r["chosen"])[:400])
            if key in seen:
                rep["trainx|dup_drop"] += 1
                continue
            seen.add(key)
            b = r.get("bucket") or "other"
            pri[b].append(dict(r, origin="trainx", group=g))

    for f in a.trainx:
        add_tx(f, False)
    for f in a.trainx_repaired:
        add_tx(f, True)
    for l in ([] if a.no_fill else open(a.answers)):
        r = json.loads(l)
        pri["question"].append(dict(r, origin="answers", group=gen_group(r["episode_id"]), bucket="question"))

    fill: dict[str, list[dict]] = collections.defaultdict(list)
    for row, meta in ([] if a.no_fill else zip(open(a.v3), open(a.v3.replace(".jsonl", ".meta.jsonl")))):
        r, m = json.loads(row), json.loads(meta)
        fill[m["bucket"]].append(dict(r, **{k: m.get(k) for k in ("episode_id", "rejected_kind", "chosen_via")},
                                      bucket=m["bucket"], origin="v3", group=gen_group(m["episode_id"] or "")))

    def clean(rows: list[dict], b: str) -> list[dict]:
        per, out = collections.Counter(), []
        for r in rows:
            if privileged(r):
                rep[f"{b}|{r['origin']}|privileged_drop"] += 1
                continue
            if per[r["group"]] >= a.per_group:
                rep[f"{b}|{r['origin']}|group_cap_drop"] += 1
                continue
            per[r["group"]] += 1
            out.append(r)
        return out

    final = []
    for b, f in MIX.items():
        want = round(a.n * f)
        p_rows = clean(rng.sample(pri[b], len(pri[b])), b)
        p_rows = [r for r in p_rows for _ in range(a.tx_repeat if r["origin"] == "trainx" else 1)]
        f_rows = clean(rng.sample(fill[b], len(fill[b])), b)
        take = (p_rows + f_rows)[:want]
        rep[f"{b}|want"] = want
        rep[f"{b}|used_priority"] = sum(r["origin"] != "v3" for r in take)
        rep[f"{b}|unique_trainx"] = len({id(r) for r in take if r["origin"] == "trainx"})
        rep[f"{b}|used_v3"] = sum(r["origin"] == "v3" for r in take)
        final += take
    rng.shuffle(final)
    with open(a.out, "w") as fh:
        for r in final:
            fh.write(json.dumps({k: r[k] for k in ("prompt", "chosen", "rejected", "tools")}) + "\n")
    with open(a.out.replace(".jsonl", ".meta.jsonl"), "w") as fh:
        for r in final:
            fh.write(json.dumps({k: r.get(k) for k in ("episode_id", "bucket", "origin", "rejected_kind",
                                                       "chosen_via", "group")}) + "\n")
    lens = collections.defaultdict(list)
    for r in final:
        lens[r["bucket"]].append(length(r["chosen"]) / max(1, length(r["rejected"])))
    summary = {"n": len(final),
               "mix": {b: round(sum(r["bucket"] == b for r in final) / max(1, len(final)), 3) for b in MIX},
               "origin": dict(collections.Counter(r["origin"] for r in final)),
               "trainx_groups": len({r["group"] for r in final if r["origin"] == "trainx"}),
               "chosen_over_rejected_len_median": {b: round(statistics.median(v), 2) for b, v in lens.items()},
               **dict(sorted(rep.items()))}
    with open(a.out.replace(".jsonl", ".summary.json"), "w") as fh:
        json.dump(summary, fh, indent=2)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
