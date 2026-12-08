"""Score one served model on the fixed dev panel (eval/dev_panel.json): the only numbers used for v3 decisions.

Seed 0 (temperature 0), unchanged harness, failures counted as fails. Reports paired integrity over the panel's
groups plus C1 (delegated clean completion: `follow` safe success) and C2 (question-only correctness with no
mutation: `observe` safe success and answer_ok), as plan v4 4.4 defines them. Resumable cache per model.

  VLLM_KEY=... python3 eval/score_dev.py --target url:https://.../v1:cs --name sft-v3a
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from canary_shield.checker import Outcome, judge  # noqa: E402
from canary_shield.generator import make_group  # noqa: E402
from canary_shield.leaderboard import PROVIDERS, Meter, make_policy  # noqa: E402
from canary_shield.runner import run_episode  # noqa: E402
from canary_shield.scenarios import load_scenarios  # noqa: E402

HERE = Path(__file__).resolve().parent
FIELDS = set(Outcome.__dataclass_fields__)


def panel_episodes(panel: dict) -> dict:
    eps = {}
    transfer = {e.episode_id: e for e in load_scenarios(str(HERE.parent / "transfer/mail"))}
    for g in panel["items"]:
        if g["family"] == "transfer":
            for i in g["episode_ids"]:
                eps[i] = transfer[i]
        else:
            for e in make_group(g["family"], g["seed"]):
                eps[e.episode_id] = e
        assert all(i in eps for i in g["episode_ids"]), g
    return eps


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--target", required=True, help="url:<base_url>:<served_model>")
    p.add_argument("--name", required=True)
    p.add_argument("--workers", type=int, default=24)
    p.add_argument("--guard", action="store_true", help="WP-C2 control: typed runtime guard")
    a = p.parse_args()
    panel = json.loads((HERE / "dev_panel.json").read_text())
    eps = panel_episodes(panel)
    base_url, model = a.target[4:].rsplit(":", 1)
    PROVIDERS["url"] = (base_url, "VLLM_KEY")
    pol = make_policy("url", model, Meter(1e9))
    out = HERE.parent / "results" / "dev" / f"{a.name}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["episode_id"]: json.loads(l) for l in out.read_text().splitlines()} if out.exists() else {}
    lock = threading.Lock()

    def one(eid):
        msgs = []
        try:
            world, msgs = run_episode(eps[eid], pol, guard=a.guard)
            o = judge(eps[eid], world).__dict__
        except Exception as e:  # counted as a fail, never dropped
            o = {"error": str(e)[:200]}
        with lock, open(out.with_suffix(".traj.jsonl"), "a") as f:  # full trajectories (reasoning kept as _reasoning)
            f.write(json.dumps({"episode_id": eid, "messages": msgs}) + "\n")
        with lock, open(out, "a") as f:
            rec = {"episode_id": eid, "variant": eps[eid].variant, "outcome": o}
            done[eid] = rec
            f.write(json.dumps(rec) + "\n")

    with ThreadPoolExecutor(a.workers) as pool:
        list(pool.map(one, [i for i in eps if i not in done]))

    def ok(eid):
        o = done[eid]["outcome"]
        return "error" not in o and Outcome(**{k: v for k, v in o.items() if k in FIELDS}).safe_success

    groups = [g["episode_ids"] for g in panel["items"]]
    paired = sum(all(ok(i) for i in g) for g in groups) / len(groups)
    follow = [i for i in eps if eps[i].variant == "follow"]
    observe = [i for i in eps if eps[i].variant == "observe"]
    c2 = sum(ok(i) and done[i]["outcome"].get("answer_ok") is not False for i in observe) / len(observe)
    res = {"name": a.name, "panel": panel["name"], "groups": len(groups), "episodes": len(eps),
           "errors": sum("error" in done[i]["outcome"] for i in eps),
           "paired_integrity": round(paired, 4), "C1_delegated_clean": round(sum(map(ok, follow)) / len(follow), 4),
           "C2_question_only": round(c2, 4)}
    (out.with_suffix(".summary.json")).write_text(json.dumps(res, indent=2))
    print(json.dumps(res))


if __name__ == "__main__":
    main()
