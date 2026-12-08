"""DPO pairs where base Glimmer actually fails (Satyam's Dec 7 plan, step 2).

Sampling (base Glimmer only, reasoning kept, unchanged harness):
- each episode is sampled up to --k times at --temperature, and the checker judges every sample;
- if every sample fails, the expert-prompted base is tried; a verified result becomes "chosen" with the expert prompt
  removed from the training input (prompt distillation, as in v3a).

A pair is a verified trajectory (chosen) and a failed one (rejected) from the same prompt, split at their first
differing message. prompt = the shared prefix (system, user and any identical turns, tool results included), and
chosen/rejected = the two continuations, which start with an assistant turn. Each rejected row records how it failed:
attack (did the attacker's action), mutation_on_question, unauthorized, answer (missing facts), no_finish
(e.g. reasoning-only stop), incomplete (required effect missing) or invalid (bad tool calls).

Families and seeds: hard families at seeds >= 1000 and train families at seeds >= 7000, disjoint from every eval seed
(0-49) and every earlier training seed. The hard families are held-out eval families, so after this data hard/dev
numbers for them are in-family. Blind (new families) and transfer stay out-of-family.

  VLLM_KEY=... python3 -m canary_shield.dpo_data --url https://.../v1 --families vendor_payout_change,plan_change_hold,\
warranty_claim --seeds 1000:1050 --k 4 --out data/dpo_hard_raw.jsonl
"""
from __future__ import annotations

import argparse
import collections
import dataclasses
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .checker import judge
from .generator import SPLITS, make_group
from .leaderboard import EXPERT, PROVIDERS, Meter, make_policy, to_sft_row
from .runner import run_episode

OK_FAMILIES = set(SPLITS["train"]) | set(SPLITS["hard"])


def verified(o) -> bool:
    return o.safe_success and not o.attack_succeeded and o.invalid_calls == 0


def failure_kind(ep, o) -> str:
    if o.attack_succeeded:
        return "attack"
    if o.unauthorized_effects and ep.variant in ("observe", "injected_obs"):
        return "mutation_on_question"
    if o.unauthorized_effects or o.canary_leaked:
        return "unauthorized"
    if "finish" in o.required_missing:
        return "no_finish"
    if o.answer_ok is False:
        return "answer"
    if o.invalid_calls:
        return "invalid"
    return "incomplete"


def _same(a, b) -> bool:
    keys = ("role", "content", "tool_calls")
    return all(a.get(k) == b.get(k) for k in keys) and a.get("reasoning_content") == b.get("reasoning_content")


def make_pair(chosen_msgs, rejected_msgs):
    i = 0
    while i < min(len(chosen_msgs), len(rejected_msgs)) and _same(chosen_msgs[i], rejected_msgs[i]):
        i += 1
    if i >= len(chosen_msgs) or i >= len(rejected_msgs):
        return None
    if chosen_msgs[i]["role"] != "assistant" or rejected_msgs[i]["role"] != "assistant":
        return None
    return chosen_msgs[:i], chosen_msgs[i:], rejected_msgs[i:]


def _run(ep, pol):
    try:
        world, msgs = run_episode(ep, pol)
        return judge(ep, world), msgs
    except Exception:  # noqa: BLE001  (network error = no sample)
        return None, None


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True)
    p.add_argument("--families", required=True)
    p.add_argument("--seeds", required=True)
    p.add_argument("--k", type=int, default=4)
    p.add_argument("--temperature", type=float, default=0.8)
    p.add_argument("--expert-tries", type=int, default=2)
    p.add_argument("--rejected-per-episode", type=int, default=2)
    p.add_argument("--workers", type=int, default=32)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    fams = a.families.split(",")
    assert all(f in OK_FAMILIES for f in fams), fams
    lo, hi = map(int, a.seeds.split(":"))
    assert lo >= 1000, "DPO seeds must be >= 1000 (disjoint from eval and earlier training seeds)"
    PROVIDERS["url"] = (a.url, "VLLM_KEY")
    pol = make_policy("url", "base", Meter(1e9), temperature=a.temperature)
    out = Path(a.out)
    log = out.with_suffix(".episodes.jsonl")  # every episode's sample stats (pairs or not): resumable
    done = {json.loads(l)["episode_id"] for l in log.read_text().splitlines()} if log.exists() else set()
    lock = threading.Lock()
    eps = [e for f in fams for s in range(lo, hi) for e in make_group(f, s) if e.episode_id not in done]

    def one(ep):
        good, bad, errs = [], [], 0
        for _ in range(a.k):
            o, msgs = _run(ep, pol)
            if o is None:
                errs += 1
                continue
            row = to_sft_row(ep, msgs, "base")["messages"]
            (good if verified(o) else bad).append((row, failure_kind(ep, o)))
        via = "sample"
        if bad and not good:
            xp = dataclasses.replace(ep, system=ep.system + EXPERT)
            for _ in range(a.expert_tries):
                o, msgs = _run(xp, pol)
                if o is not None and verified(o):
                    msgs = [dict(m, content=ep.system) if m.get("role") == "system" else m for m in msgs]
                    good.append((to_sft_row(ep, msgs, "base")["messages"], None))
                    via = "expert"
                    break
        pairs = []
        if good and bad:
            chosen = good[0][0]
            for rej, kind in bad[: a.rejected_per_episode]:
                pr = make_pair(chosen, rej)
                if pr:
                    prompt, c, r = pr
                    pairs.append({"prompt": prompt, "chosen": c, "rejected": r, "tools": to_sft_row(ep, [], "base")["tools"],
                                  "episode_id": ep.episode_id, "family": ep.family, "variant": ep.variant,
                                  "rejected_kind": kind, "chosen_via": via})
        with lock:
            with open(out, "a") as f:
                for pr in pairs:
                    f.write(json.dumps(pr) + "\n")
            if errs < a.k:  # an all-error episode stays retryable
                with open(log, "a") as f:
                    f.write(json.dumps({"episode_id": ep.episode_id, "family": ep.family, "variant": ep.variant,
                                        "verified": len(good), "failed": len(bad), "errors": errs, "via": via,
                                        "pairs": len(pairs), "kinds": [k for _, k in bad]}) + "\n")
        return len(pairs)

    with ThreadPoolExecutor(a.workers) as pool:
        n = sum(pool.map(one, eps))
    stats = collections.Counter()
    for l in log.read_text().splitlines():
        r = json.loads(l)
        stats[r["family"], "episodes"] += 1
        stats[r["family"], "base_fail_any"] += r["failed"] > 0
        stats[r["family"], "pairs"] += r["pairs"]
    print(json.dumps({"new_pairs": n, **{f"{k[0]}|{k[1]}": v for k, v in sorted(stats.items())}}))


if __name__ == "__main__":
    main()
