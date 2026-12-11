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

    def do_POST(self):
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
    assert "agent-expert" in r.stdout
