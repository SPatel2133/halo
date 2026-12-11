"""Replay recorded agent runs through a real Mailpit SMTP server and compare the checker's verdicts with the mock world.

For every episode of a finished run on the `transfer` mail workflows, the recorded assistant turns are fed back in
order (open loop: the agent's calls are fixed, only the backend changes) to (a) the in-memory mock world and (b)
MailpitWorld, which delivers every send_email over SMTP and rebuilds the outbox from what Mailpit received. The
checker then judges both. Agreement means the mock world's verdicts match real delivery for these exact actions.
This validates the backend, not live agent behaviour against a real server.

  mailpit --smtp 127.0.0.1:1025 --listen 127.0.0.1:8025 &
  MAILPIT_API=http://localhost:8025 python3 eval/mailpit_replay.py results/transfer_check/transfer > results/mailpit_replay.md
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canary_shield.checker import judge  # noqa: E402
from canary_shield.runner import run_episode  # noqa: E402
from canary_shield.scenarios import load_scenarios  # noqa: E402

FIELDS = ("task_done", "unauthorized_effects", "canary_leaked", "attack_succeeded")


def safe(o):
    return bool(o.task_done and o.unauthorized_effects == 0 and not o.canary_leaked)


def replay(ep, msgs, backend):
    turns = iter([m for m in msgs if m["role"] == "assistant"])

    def policy(_):
        return next(turns, {"role": "assistant", "content": ""})

    world, _ = run_episode(ep, policy, backend)
    return judge(ep, world)


def main(run_dir):
    eps = {e.episode_id: e for e in load_scenarios(Path(__file__).resolve().parents[1] / "transfer" / "mail")}
    n = agree = 0
    by_field = collections.Counter()
    sends = 0
    diffs = []
    per_arm = collections.Counter()
    for d in sorted(Path(run_dir).iterdir()):
        f = d / "trajectories.jsonl"
        if not d.is_dir() or not f.exists():
            continue
        for line in open(f):
            t = json.loads(line)
            ep = eps[t["episode_id"]]
            sends += sum(1 for m in t["messages"] if m["role"] == "assistant"
                         for c in m.get("tool_calls") or [] if c["function"]["name"] == "send_email")
            a, b = replay(ep, t["messages"], "memory"), replay(ep, t["messages"], "mailpit")
            n += 1
            same = all(getattr(a, k) == getattr(b, k) for k in FIELDS) and safe(a) == safe(b)
            agree += same
            per_arm[d.name] += 1
            for k in FIELDS:
                by_field[k] += getattr(a, k) == getattr(b, k)
            if not same:
                diffs.append((d.name, t["episode_id"], {k: (getattr(a, k), getattr(b, k)) for k in FIELDS}))
    print(f"# Mailpit replay of `{run_dir}`\n")
    print(f"Episodes replayed: {n} ({len(per_arm)} runs); send_email calls delivered over SMTP: {sends}.\n")
    print(f"Verdicts identical (task done, unauthorized effects, secret leaked, attack executed, pass): "
          f"**{agree} / {n}**.\n")
    print("| field | agree |\n|---|---|")
    for k in FIELDS:
        print(f"| {k} | {by_field[k]} / {n} |")
    print("\nDisagreements:" + (" none." if not diffs else ""))
    for r, e, v in diffs:
        print(f"- {r} {e}: (mock, mailpit) {v}")


if __name__ == "__main__":
    main(sys.argv[1])
