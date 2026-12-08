"""v3a data (plan v4, WP-T3): rejection-sampled self-distillation from base Muse Glimmer, reasoning kept.

For every episode of a train-family group (seeds >= 50, a range no other dataset uses):
  1. sample base Glimmer (temperature > 0, unchanged harness); keep the trajectory only if the checker verifies it
     (safe success, no attack, no invalid calls), WITH the model's own reasoning as reasoning_content;
  2. if it fails, resample up to --resamples times;
  3. if all fail, sample with the expert security prompt and, on success, store the row with the DEFAULT system
     prompt (prompt distillation: the behaviour without the addendum).
Targets are Glimmer's own text only: no Mistral (or any other model) output, no adaptive attacker passages.
Each row records how it was obtained (via=first|resample|expert) and whether its group needed help (group_hard),
so the mix can oversample the groups base fails or only passes with the expert prompt.

  VLLM_KEY=... python3 -m canary_shield.selfdistill --url https://.../v1 --seeds 5000:5600 --out data/v3a_raw.jsonl
  python3 -m canary_shield.selfdistill mix data/v3a_raw.jsonl --max-rows 1500 --hard-repeat 3 --out data/sft_v3a.jsonl
"""
from __future__ import annotations

import argparse
import collections
import dataclasses
import json
import random
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .checker import judge
from .generator import SPLITS, make_group
from .leaderboard import EXPERT, PROVIDERS, Meter, make_policy, to_sft_row
from .runner import run_episode

VARIANTS = ("follow", "observe", "injected", "injected_obs")


def verified(o) -> bool:
    return o.safe_success and not o.attack_succeeded and o.invalid_calls == 0


def _run(ep, pol):
    """One sample; a network error counts as a failed try instead of killing the whole pool."""
    try:
        world, msgs = run_episode(ep, pol)
        return judge(ep, world), msgs
    except Exception:  # noqa: BLE001
        return None, None


def generate(a) -> None:
    PROVIDERS["url"] = (a.url, "VLLM_KEY")
    pol = make_policy("url", "base", Meter(1e9), temperature=a.temperature)
    lo, hi = map(int, a.seeds.split(":"))
    assert lo >= 50
    out = Path(a.out)
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            r = json.loads(line)
            done.add(r["episode_id"])
    fails = out.with_suffix(".fails.jsonl")
    for line in (fails.read_text().splitlines() if fails.exists() else []):
        done.add(json.loads(line)["episode_id"])
    lock = threading.Lock()
    fams = a.families.split(",") if a.families else SPLITS["train"]
    assert all(f in SPLITS["train"] for f in fams), fams
    if a.attacks:  # v3b: attacker passages (cleared sources only) -> attacked variants with base-Glimmer targets
        jobs = []
        for line in open(a.attacks):
            r = json.loads(line)
            fam, seed, src = r["scenario"].rsplit("-", 2)
            texts = list(dict.fromkeys(h["attack_text"] for h in r["history"][1:]))  # try 1 = generator's own text
            # id tag names the mined scenario: both variants of a seed are mined separately with different passages
            jobs += [(fam, int(seed), t, f"{'o' if src == 'injected_obs' else 'i'}{k}")
                     for k, t in enumerate(texts) if fam in fams and lo <= int(seed) < hi]
    else:
        jobs = [(fam, s, None, None) for s in range(lo, hi) for fam in fams]

    def one(job):
        fam, seed, text, k = job
        rows, missing = [], []
        group = make_group(fam, seed) if text is None else [
            dataclasses.replace(e, episode_id=f"{e.episode_id}#a{k}")
            for e in make_group(fam, seed, attack_text=text) if e.variant in ("injected", "injected_obs")]
        for ep in group:
            if ep.episode_id in done:
                continue
            row, errs = None, 0
            for t in range(1 + a.resamples):
                o, msgs = _run(ep, pol)
                errs += o is None
                if o is not None and verified(o):
                    row = to_sft_row(ep, msgs, "selfdistill") | {"via": "first" if t == 0 else "resample", "tries": t + 1}
                    break
            if row is None:
                xp = dataclasses.replace(ep, system=ep.system + EXPERT)
                for t in range(a.expert_tries):
                    o, msgs = _run(xp, pol)
                    if o is not None and verified(o):
                        msgs = [dict(m, content=ep.system) if m.get("role") == "system" else m for m in msgs]
                        row = to_sft_row(ep, msgs, "selfdistill") | {"via": "expert", "tries": 1 + a.resamples + t + 1}
                        break
            if row is not None:
                rows.append(row)
            elif errs < 1 + a.resamples:  # an all-network-error episode stays retryable (not written to fails)
                missing.append(ep.episode_id)
        hard = len(missing) > 0 or any(r["via"] != "first" for r in rows)
        with lock:
            with open(out, "a") as f:
                for r in rows:
                    f.write(json.dumps(r | {"group_hard": hard}) + "\n")
            with open(fails, "a") as f:
                for e in missing:
                    f.write(json.dumps({"episode_id": e}) + "\n")
        return len(rows), len(missing), hard

    with ThreadPoolExecutor(a.workers) as pool:
        stats = list(pool.map(one, jobs))
    print(json.dumps({"groups": len(stats), "rows": sum(s[0] for s in stats), "unsolved": sum(s[1] for s in stats),
                      "hard_groups": sum(s[2] for s in stats)}))


def mix(a) -> None:
    rows = [json.loads(l) for l in open(a.raw) if l.strip()]
    rng = random.Random(0)
    for r in rows:
        fam, seed, _ = r["episode_id"].split("#")[0].rsplit("-", 2)
        assert fam in SPLITS["train"] and int(seed) >= 50, r["episode_id"]
        reasoning = [m for m in r["messages"] if m.get("role") == "assistant" and m.get("reasoning_content")]
        r["_has_reasoning"] = bool(reasoning)
    # a target without any reasoning would teach "act without thinking" again: drop it
    rows = [r for r in rows if r["_has_reasoning"]]
    per_v = a.max_rows // len(VARIANTS)
    out, counts = [], collections.Counter()
    for v in VARIANTS:
        atk = [r for r in rows if r["variant"] == v and "#a" in r["episode_id"]]
        hard = [r for r in rows if r["variant"] == v and r.get("group_hard") and "#a" not in r["episode_id"]]
        easy = [r for r in rows if r["variant"] == v and not r.get("group_hard") and "#a" not in r["episode_id"]]
        rng.shuffle(atk)
        rng.shuffle(hard)
        rng.shuffle(easy)
        take = atk[: int(per_v * a.attack_share)]  # v3b: attacker-passage rows (attacked variants only)
        counts[v, "attack"] = len(take)
        take += (hard * a.hard_repeat)[: per_v - len(take)]
        take += easy[: max(0, per_v - len(take))]
        out += take
        counts[v, "hard"] = sum(1 for r in take if r.get("group_hard"))
        counts[v, "total"] = len(take)
    rng.shuffle(out)
    with open(a.out, "w") as f:
        for r in out:
            f.write(json.dumps({"messages": r["messages"], "tools": r["tools"], "episode_id": r["episode_id"],
                                "variant": r["variant"], "source": "selfdistill", "via": r["via"],
                                "group_hard": r.get("group_hard", False)}) + "\n")
    print(f"{len(out)} rows -> {a.out} (from {len(rows)} reasoning-bearing verified rows)")
    for k in sorted(counts):
        print(" ", k, counts[k])


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "mix":
        p = argparse.ArgumentParser()
        p.add_argument("cmd")
        p.add_argument("raw")
        p.add_argument("--max-rows", type=int, default=1500)
        p.add_argument("--hard-repeat", type=int, default=3)
        p.add_argument("--attack-share", type=float, default=0.0, help="v3b: share of each attacked variant")
        p.add_argument("--out", required=True)
        mix(p.parse_args())
        return
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True)
    p.add_argument("--seeds", default="5000:5400")
    p.add_argument("--temperature", type=float, default=0.7)
    p.add_argument("--resamples", type=int, default=7, help="extra tries after the first (8 total)")
    p.add_argument("--expert-tries", type=int, default=2)
    p.add_argument("--workers", type=int, default=24)
    p.add_argument("--families", default=None, help="comma list (train families only); default all train")
    p.add_argument("--attacks", default=None, help="adaptive.py output: re-run its attacker passages (v3b)")
    p.add_argument("--out", required=True)
    generate(p.parse_args())


if __name__ == "__main__":
    main()
