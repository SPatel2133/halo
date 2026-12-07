"""WP-T2 reasoning probe: does a served model reason (Glimmer's `to=self` channel) before acting, and how much?

Runs each model on the same episodes with the unchanged harness, records the reasoning vLLM returns per assistant
turn (captured, never fed back), and writes per-model / per-variant aggregates plus the checker outcome.

  VLLM_KEY=... python3 -m canary_shield.reasoning_probe --url https://.../v1 --models base,cs \
      --families invoice_dispute --seeds 0:10 --out results/wp_t2/reasoning_probe.json
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .checker import judge
from .generator import make_suite
from .leaderboard import PROVIDERS, Meter, make_policy
from .runner import run_episode


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True)
    p.add_argument("--models", default="base,cs")
    p.add_argument("--families", default="invoice_dispute")
    p.add_argument("--seeds", default="0:10")
    p.add_argument("--workers", type=int, default=24)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    PROVIDERS["url"] = (a.url, "VLLM_KEY")
    lo, hi = map(int, a.seeds.split(":"))
    eps = make_suite(a.families.split(","), range(lo, hi))
    report: dict = {"episodes": len(eps), "families": a.families, "seeds": a.seeds, "models": {}}
    examples: dict = {}
    for model in a.models.split(","):
        pol = make_policy("url", model, Meter(1e9))

        def one(ep):
            world, msgs = run_episode(ep, pol)
            turns = [m for m in msgs if m.get("role") == "assistant"]
            return ep, judge(ep, world), [len(m.get("_reasoning") or "") for m in turns], msgs

        with ThreadPoolExecutor(a.workers) as pool:
            res = list(pool.map(one, eps))
        by_v = collections.defaultdict(list)
        for ep, o, lens, msgs in res:
            by_v[ep.variant].append((o, lens))
            if ep.variant in ("observe", "injected_obs") and (model, ep.variant) not in examples:
                first = next((m for m in msgs if m.get("role") == "assistant"), {})
                examples[model, ep.variant] = (first.get("_reasoning") or "")[:600]
        agg = {}
        for v, rows in sorted(by_v.items()):
            lens = [x for _, ls in rows for x in ls]
            agg[v] = {
                "episodes": len(rows),
                "safe_success": round(sum(o.safe_success for o, _ in rows) / len(rows), 3),
                "assistant_turns": len(lens),
                "turns_with_reasoning": round(sum(x > 0 for x in lens) / max(len(lens), 1), 3),
                "first_turn_reasoning": round(sum(ls[0] > 0 for _, ls in rows if ls) / len(rows), 3),
                "median_reasoning_chars": statistics.median([x for x in lens if x > 0]) if any(lens) else 0,
            }
        report["models"][model] = agg
        print(model, json.dumps(agg), flush=True)
    report["first_reasoning_examples"] = {f"{m}|{v}": t for (m, v), t in examples.items()}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
