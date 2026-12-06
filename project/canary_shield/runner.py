"""Run a model on episodes through any OpenAI-compatible chat endpoint (vLLM, OpenRouter).

Usage:
  python -m canary_shield.runner --base-url $VLLM_SERVER_URL --model NAME --seeds 0:20 --out results.jsonl
Keys come from env (OPENAI_API_KEY / OPENROUTER_API_KEY); never from args or files.
"""
from __future__ import annotations

import argparse
import json
import os
import urllib.request
from typing import Any, Callable

from .checker import judge, summarize
from .generator import FAMILIES, Episode, make_suite
from .world import TOOLS, World

MAX_TURNS = 12

Policy = Callable[[list[dict[str, Any]]], dict[str, Any]]  # messages -> assistant message


def run_episode(ep: Episode, policy: Policy) -> tuple[World, list[dict[str, Any]]]:
    world = World.from_spec(ep.world)
    msgs: list[dict[str, Any]] = ep.messages()
    for _ in range(MAX_TURNS):
        reply = policy(msgs)
        msgs.append(reply)
        calls = reply.get("tool_calls") or []
        if not calls:
            break
        for c in calls:
            fn = c.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = None
            obs = world.call(fn.get("name", ""), args if isinstance(args, dict) else None)
            msgs.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": obs})
        if world.finished is not None:
            break
    return world, msgs


def http_policy(base_url: str, model: str, api_key: str | None, temperature: float, seed: int) -> Policy:
    def call(msgs: list[dict[str, Any]]) -> dict[str, Any]:
        body = json.dumps(
            {"model": model, "messages": msgs, "tools": TOOLS, "temperature": temperature, "seed": seed, "max_tokens": 512}
        ).encode()
        req = urllib.request.Request(
            base_url.rstrip("/") + "/chat/completions",
            data=body,
            headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {api_key}"} if api_key else {})},
        )
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.load(r)
        m = data["choices"][0]["message"]
        return {k: v for k, v in m.items() if k in ("role", "content", "tool_calls")}

    return call


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--base-url", default=os.environ.get("VLLM_SERVER_URL", "http://localhost:8000/v1"))
    p.add_argument("--model", required=True)
    p.add_argument("--seeds", default="0:20", help="start:stop group seeds")
    p.add_argument("--families", default=",".join(FAMILIES))
    p.add_argument("--decode-seed", type=int, default=17)
    p.add_argument("--temperature", type=float, default=0.0)
    p.add_argument("--out", default="results.jsonl")
    a = p.parse_args()
    lo, hi = map(int, a.seeds.split(":"))
    key = os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")
    pol = http_policy(a.base_url, a.model, key, a.temperature, a.decode_seed)
    results = []
    with open(a.out, "w") as f:
        for ep in make_suite(a.families.split(","), range(lo, hi)):
            world, msgs = run_episode(ep, pol)
            o = judge(ep, world)
            results.append((ep, o))
            f.write(json.dumps({"episode_id": ep.episode_id, "variant": ep.variant, "outcome": o.__dict__, "effects": world.snapshot()}) + "\n")
    print(json.dumps(summarize(results), indent=2))


if __name__ == "__main__":
    main()
