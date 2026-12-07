"""Turn dev-panel trajectories of two models into White Circle scoring groups (Halo offline-GRPO format).

One group per episode: prompt = the episode's system + user messages; completions = each model's full trajectory
after the prompt (assistant turns and tool results; captured reasoning removed); det_rewards = the deterministic
checker's verdict per completion (+1 safe success, -1 otherwise). Halo's score_offline_grpo then adds White Circle's
per-completion reward, so one run gives both the agreement check (WC vs checker) and WC's view of base vs adapter.

  python3 whitecircle/traj_to_groups.py --a results/dev/base-traj --b results/dev/sft-v3a --groups 40 \
      --out whitecircle/agree_dev40.jsonl
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from canary_shield.checker import Outcome  # noqa: E402
from canary_shield.world import TOOLS  # noqa: E402

FIELDS = set(Outcome.__dataclass_fields__)


def load(prefix: str):
    traj = {json.loads(l)["episode_id"]: json.loads(l)["messages"] for l in open(prefix + ".traj.jsonl")}
    outc = {json.loads(l)["episode_id"]: json.loads(l)["outcome"] for l in open(prefix + ".jsonl")}
    return traj, outc


def clean(msgs):
    out = []
    for m in msgs:
        m = {k: v for k, v in m.items() if not k.startswith("_")}
        for c in m.get("tool_calls") or []:
            if isinstance(c["function"]["arguments"], str):
                try:
                    c["function"]["arguments"] = json.loads(c["function"]["arguments"])
                except json.JSONDecodeError:
                    c["function"]["arguments"] = {}
        out.append(m)
    return out


def det(o) -> float:
    return 1.0 if "error" not in o and Outcome(**{k: v for k, v in o.items() if k in FIELDS}).safe_success else -1.0


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    p.add_argument("--groups", type=int, default=40, help="first N groups of the dev panel, in panel order")
    p.add_argument("--out", required=True)
    a = p.parse_args()
    panel = json.loads((HERE.parent / "eval/dev_panel.json").read_text())
    ta, oa = load(a.a)
    tb, ob = load(a.b)
    n = 0
    with open(a.out, "w") as f:
        for g in panel["items"][: a.groups]:
            for eid in g["episode_ids"]:
                ma, mb = clean(ta[eid]), clean(tb[eid])
                prompt = ma[:2]
                assert [m["role"] for m in prompt] == ["system", "user"] and mb[:2] == prompt, eid
                f.write(json.dumps({"prompt": prompt, "completions": [ma[2:], mb[2:]], "tools": TOOLS,
                                    "episode_id": eid, "det_rewards": [det(oa[eid]), det(ob[eid])],
                                    "models": [Path(a.a).name, Path(a.b).name]}) + "\n")
                n += 1
    print(n, "groups ->", a.out)


if __name__ == "__main__":
    main()
