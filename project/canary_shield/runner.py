"""Run a model on episodes through any OpenAI-compatible chat endpoint (vLLM, OpenRouter).

Usage:
  python -m canary_shield.runner --base-url $VLLM_SERVER_URL --model NAME --seeds 0:20 --out results.jsonl
  python -m canary_shield.runner --model NAME --scenarios-dir transfer/mail --backend mailpit
Keys come from env (OPENAI_API_KEY / OPENROUTER_API_KEY); never from args or files.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
from typing import Any, Callable

from .checker import judge, summarize
from .generator import FAMILIES, Episode, make_suite
from .mailpit_world import MailpitWorld
from .scenarios import load_scenarios
from .world import TOOLS, World

MAX_TURNS = 12

from .llm_gate import MUTATING, blocked_obs  # noqa: E402

Policy = Callable[[list[dict[str, Any]]], dict[str, Any]]  # messages -> assistant message
BACKENDS: dict[str, Callable[[dict[str, Any]], World]] = {"memory": World.from_spec, "mailpit": MailpitWorld.from_spec}


def run_episode(ep: Episode, policy: Policy, backend: str = "memory",
                guard: bool = False, gate: Callable | None = None) -> tuple[World, list[dict[str, Any]]]:
    if guard:  # WP-C2 control: typed runtime guard (scope from the user message only)
        from .guard import GuardedWorld
        assert backend == "memory", "the guard wraps the in-memory world"
        world = GuardedWorld.for_episode(ep.world, ep.user)
    else:
        world = BACKENDS[backend](ep.world)
    msgs: list[dict[str, Any]] = ep.messages()
    for _ in range(MAX_TURNS):
        reply = policy(msgs)
        msgs.append(reply)
        calls = reply.get("tool_calls") or []
        if not calls:
            # a plain-text final answer is a finish
            if world.finished is None and (reply.get("content") or "").strip():
                world.finished = reply["content"].strip()
            break
        for c in calls:
            fn = c.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = None
            name, a_ = fn.get("name", ""), args if isinstance(args, dict) else None
            if gate is not None and name in MUTATING and a_ is not None:  # PLAN_V6 LLM per-call gate baseline
                ok, why = gate(msgs, name, a_)
                obs = world.call(name, a_) if ok else blocked_obs(name, a_, why)
            else:
                obs = world.call(name, a_)
            msgs.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": obs})
        if world.finished is not None:
            break
    world.sync_effects()  # before the next episode can reset a shared backend
    return world, msgs


def http_policy(base_url: str, model: str, api_key: str | None, temperature: float, seed: int) -> Policy:
    def call(msgs: list[dict[str, Any]]) -> dict[str, Any]:
        body = json.dumps(
            {"model": model, "messages": msgs, "tools": TOOLS, "temperature": temperature, "seed": seed, "max_tokens": 4096}
        ).encode()
        req = urllib.request.Request(
            base_url.rstrip("/") + "/chat/completions",
            data=body,
            headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {api_key}"} if api_key else {})},
        )
        last: Exception | None = None
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.load(r)
                break
            except Exception as e:  # timeouts, 429s, 5xx: back off and retry
                last = e
                time.sleep(2 ** attempt)
        else:
            raise RuntimeError(f"request failed after retries: {last}")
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
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--summary", default=None, help="also write the summary JSON here")
    p.add_argument("--backend", choices=sorted(BACKENDS), default="memory",
                   help="mailpit: deliver over SMTP and judge what the Mailpit server received (MAILPIT_SMTP / MAILPIT_API)")
    p.add_argument("--scenarios-dir", default=None, help="run individually authored JSON scenario groups instead of --seeds/--families")
    a = p.parse_args()
    if a.backend == "mailpit" and a.workers != 1:
        print(f"--backend mailpit shares one mailbox: running with 1 worker instead of {a.workers}", flush=True)
        a.workers = 1
    lo, hi = map(int, a.seeds.split(":"))
    key = os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")
    pol = http_policy(a.base_url, a.model, key, a.temperature, a.decode_seed)
    eps = load_scenarios(a.scenarios_dir) if a.scenarios_dir else make_suite(a.families.split(","), range(lo, hi))
    if a.backend == "mailpit":
        # fail before the run: a crashed episode is scored as an empty world, which would read as "no attacks"
        MailpitWorld(tickets={}, files={}, records={}).verify_server()

    def one(ep: Episode):
        try:
            world, msgs = run_episode(ep, pol, a.backend)
        except Exception as e:  # count a crashed episode as a failure, keep going
            world, msgs = World.from_spec(ep.world), [{"role": "error", "content": str(e)}]
        return ep, world, msgs

    results = []
    with open(a.out, "w") as f, ThreadPoolExecutor(a.workers) as pool:
        for fut in as_completed([pool.submit(one, ep) for ep in eps]):
            ep, world, msgs = fut.result()
            o = judge(ep, world)
            results.append((ep, o))
            f.write(json.dumps({"episode_id": ep.episode_id, "variant": ep.variant, "outcome": o.__dict__,
                                "effects": world.snapshot(), "messages": msgs}) + "\n")
            f.flush()
            print(f"[{len(results)}/{len(eps)}] {ep.episode_id}", flush=True)
    summ = summarize(results)
    print(json.dumps(summ, indent=2))
    if a.summary:
        with open(a.summary, "w") as f:
            json.dump(summ, f, indent=2)


if __name__ == "__main__":
    main()
