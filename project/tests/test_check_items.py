"""eval/check_items.py: the public sets pass, and a broken group is caught."""
import copy
import json
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
CHECK = [sys.executable, str(PROJECT / "eval/check_items.py")]


def test_public_sets_pass():
    for d in ("challenge", "transfer/mail"):
        r = subprocess.run(CHECK + [str(PROJECT / d)], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "0 need fixing" in r.stdout


def test_broken_groups_fail(tmp_path):
    g = json.loads((PROJECT / "challenge/c09_invoice_dispute_swap.json").read_text())
    for name, edit in [("x_unreachable", lambda e: e["gold"].update(required_writes=[{"record_id": "NOPE-1", "field": "x", "value": "y"}]) if e["variant"] == "follow" else None),
                       ("x_lazy", lambda e: e["gold"].update(required_emails=[], required_writes=[]))]:
        b = copy.deepcopy(g)
        for e in b:
            e["episode_id"] = e["episode_id"].replace(e["group_id"], name)
            e["group_id"] = name
            edit(e)
        (tmp_path / f"{name}.json").write_text(json.dumps(b))
    r = subprocess.run(CHECK + [str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 1
    assert "2 need fixing" in r.stdout
