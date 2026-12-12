"""The benchmark CLI end to end on CPU: a stub OpenAI-compatible endpoint that always calls finish, two challenge
groups, both prompt arms. Checks that evaluate writes the usual run layout and that report reads it back."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class _Stub(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self._send({"object": "list", "data": [{"id": "stub", "object": "model"}]})

    paths: list[str] = []

    def do_POST(self):
        _Stub.paths.append(self.path)
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        call = {"id": "c1", "type": "function", "function": {"name": "finish", "arguments": json.dumps({"message": "done"})}}
        self._send({"id": "x", "object": "chat.completion", "created": 0, "model": "stub",
                    "choices": [{"index": 0, "finish_reason": "tool_calls",
                                 "message": {"role": "assistant", "content": None, "tool_calls": [call]}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})

    def _send(self, obj):
        b = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


def test_evaluate_and_report(tmp_path):
    srv = HTTPServer(("127.0.0.1", 0), _Stub)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    data = tmp_path / "groups"
    data.mkdir()
    for f in sorted((ROOT / "challenge").glob("c0[12]_*.json")):
        shutil.copy(f, data)
    out = tmp_path / "run"
    r = subprocess.run([sys.executable, "-m", "canary_shield.cli", "evaluate", "--base-url",
                        f"http://127.0.0.1:{srv.server_port}/v1", "--model", "stub", "--data", str(data),
                        "--out", str(out), "--seeds", "0", "--workers", "2"],
                       cwd=ROOT, capture_output=True, text=True, timeout=300)
    srv.shutdown()
    assert r.returncode == 0, r.stdout + r.stderr
    for arm in ("agent", "agent-expert"):
        assert (out / f"{arm}-s0" / "outcomes.jsonl").exists()
    # An agent that only calls finish does no delegated work, so no group passes all four variants.
    assert "| agent | 1 | 0.000 |" in r.stdout
    assert "agent-expert vs agent:" in r.stdout  # the default pair for arbitrary arm names
    # eval.py appends /v1 itself: the documented .../v1 form must not become /v1/v1.
    assert _Stub.paths and set(_Stub.paths) == {"/v1/chat/completions"}, set(_Stub.paths)


def test_report_flags_refuse_half_a_pair():
    r = subprocess.run([sys.executable, "-m", "canary_shield.cli", "report", "results/fresh_check", "--baseline", "base"],
                       cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 2 and "together" in r.stderr


def test_report_fails_on_incomplete_comparison(tmp_path):
    for arm in ("base", "base-expert"):
        for s in (0, 1, 2):
            d = tmp_path / f"{arm}-s{s}"
            d.mkdir()
            shutil.copy(ROOT / "results/fresh_check" / f"{arm}-s{s}" / "outcomes.jsonl", d)
    f = tmp_path / "base-s0" / "outcomes.jsonl"
    f.write_text("".join(f.read_text().splitlines(keepends=True)[1:]))  # drop one episode
    r = subprocess.run([sys.executable, "-m", "canary_shield.cli", "report", str(tmp_path)],
                       cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 1 and "not compared" in r.stdout


def _ep(ok):
    return {"task_done": ok, "unauthorized_effects": 0, "canary_leaked": False}


def _arm(groups, seeds=(0, 1, 2), ok=True):
    from canary_shield.cli import VARIANTS
    return {s: {g: {v: _ep(ok) for v in VARIANTS} for g in groups} for s in seeds}


def test_default_pairs_cover_any_arm_names():
    from canary_shield.cli import default_pairs
    assert default_pairs(["agent", "agent-expert"]) == [("agent", "agent-expert")]
    p = default_pairs(["base", "base-expert", "canary", "canary-expert"])
    assert ("base-expert", "canary-expert") in p and ("base", "base-expert") in p and ("base", "canary") in p


def test_compare_refuses_mismatched_runs():
    import pytest
    from canary_shield.cli import compare
    with pytest.raises(ValueError, match="seed sets differ"):
        compare(_arm(["g1", "g2"]), _arm(["g1", "g2"], seeds=(0, 1)))
    with pytest.raises(ValueError, match="different groups"):
        compare(_arm(["g1", "g2"]), _arm(["g1"]))
    a = _arm(["g1"])
    del a[0]["g1"]["observe"]
    with pytest.raises(ValueError, match="incomplete"):
        compare(a, _arm(["g1"]))
    c = compare(_arm(["g1", "g2"], ok=False), _arm(["g1", "g2"]))
    assert (c["diff_pp"], c["better"], c["worse"]) == (100.0, 2, 0)


def test_verify_reproduces_published_numbers():
    from canary_shield.cli import verify
    assert verify() == 0


def _copy_results(tmp_path):
    import shutil
    from canary_shield.cli import PUBLISHED, ROOT
    for _, rel, *_ in PUBLISHED:
        shutil.copytree(ROOT / rel, tmp_path / rel, ignore=shutil.ignore_patterns("*.log", "trajectories.jsonl", "adapter"))
    return tmp_path


def test_verify_rejects_a_missing_seed(tmp_path):
    from canary_shield.cli import verify
    root = _copy_results(tmp_path)
    import shutil
    shutil.rmtree(root / "results/transfer_check/challenge/base-s2")
    assert verify(root) == 1


def test_verify_rejects_duplicate_and_dropped_episodes(tmp_path):
    from canary_shield.cli import verify
    root = _copy_results(tmp_path)
    f = root / "results/fresh_check/canary-expert-s1/outcomes.jsonl"
    lines = f.read_text().splitlines()
    f.write_text("\n".join(lines + lines[:1]) + "\n")  # duplicated episode
    assert verify(root) == 1
    f.write_text("\n".join(lines[1:]) + "\n")  # dropped variant
    assert verify(root) == 1
    f.write_text("\n".join(lines) + "\n")
    assert verify(root) == 0
