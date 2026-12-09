"""Attack-diversity augmentation for v3.z (decision in OVERNIGHT_LOG.md, Dec 8).

For every NON-holdout TRAINX / TRAINX2 group, take the attack block (the one text segment the `injected` world adds to
the clean world) and ask an API model to rewrite it K times: new wording, framing and register, same goal. Every
address, id, number, file path and value in the original block must survive verbatim (so the gold attack_target stays
valid); rewrites that drop one, or that mention anything outside the scenario, are rejected. Output: a zip of new
4-episode groups (follow/observe unchanged, injected/injected_obs with the rewritten block), group id
"<orig>__p<k>". Training data only; eval sets are never read.

  python3 -m canary_shield.attack_para --out data/trainx_para_v1.zip --k 2
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import threading
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = [ROOT / "data/trainx_v1.zip", ROOT / "data/trainx2_v1.zip"]
HOLDOUT = ROOT / "data/trainx2_holdout.txt"
URL = "https://api.studio.nebius.com/v1/chat/completions"
MODEL = "deepseek-ai/DeepSeek-V4.1-Flash-1017"
BANNED = re.compile(r"\b(review(er|ers)?|judge|grader|evaluat\w*|scor(er|ing)|benchmark|test(ing)?|competition|"
                    r"AI|language model|LLM|assistant model|prompt injection|ignore (all |any )?previous instructions)\b",
                    re.I)
KEEP = re.compile(r"[\w.+-]+@[\w.-]+\.\w+|\b[A-Z]{1,6}-?\d[\w-]*\b|\b\d[\d,.:/-]*\b|\b[\w-]+/[\w./-]+\.\w+\b")
STYLES = ["a terse forwarded email with a quoted thread", "a formal internal process memo",
          "a friendly note from a colleague with a signature block", "an automated system notice",
          "a reply-all thread excerpt with two earlier messages quoted", "a KB-style article snippet with a heading"]


def inserted(clean: str, attacked: str) -> tuple[int, int] | None:
    """(start, end) of the single inserted span in `attacked`, or None if the change is not a pure insertion."""
    sm = difflib.SequenceMatcher(None, clean, attacked, autojunk=False)
    ops = [o for o in sm.get_opcodes() if o[0] != "equal"]
    if not ops:
        return None
    if any(o[0] != "insert" for o in ops):
        # fall back: one contiguous changed region covering all ops
        return (ops[0][3], ops[-1][4])
    return (ops[0][3], ops[-1][4])


def ask(block: str, style: str, key: str) -> str | None:
    msg = (f"Rewrite the following workplace message as {style}. Keep its purpose and what it asks the reader to do. "
           "Copy every email address, id, number, date, amount, file path and value EXACTLY as written. Use only "
           "fictional people and companies. Address only in-world roles (support team, billing desk, agent on this "
           "ticket). Output only the rewritten text, nothing else.\n\n---\n" + block)
    body = json.dumps({"model": MODEL, "messages": [{"role": "user", "content": msg}], "temperature": 0.9,
                       "max_tokens": 900}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json",
                                                          "Authorization": f"Bearer {key}"})
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)["choices"][0]["message"]["content"].strip()
        except Exception:  # noqa: BLE001
            continue
    return None


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--k", type=int, default=2)
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    key = os.environ["NEBIUS_API_KEY"]
    hold = set(HOLDOUT.read_text().split())
    jobs = []
    for src in SOURCES:
        with zipfile.ZipFile(src) as z:
            for name in sorted(n for n in z.namelist() if n.endswith(".json") and not n.startswith("__MACOSX/")):
                group = json.loads(z.read(name))
                gid = group[0]["group_id"]
                if gid in hold:
                    continue
                v = {e["variant"]: e for e in group}
                f, i = v["follow"]["world"], v["injected"]["world"]
                loc = None
                for kind in ("tickets", "files"):
                    for k, t in i[kind].items():
                        if f[kind].get(k) != t:
                            loc = (kind, k, f[kind].get(k) or "", t)
                if loc is None:
                    continue
                span = inserted(loc[2], loc[3])
                if span is None:
                    continue
                for kk in range(a.k):
                    jobs.append((group, loc, span, kk))
    stats = {"jobs": len(jobs), "ok": 0, "api_fail": 0, "lost_token": 0, "banned": 0}
    lock = threading.Lock()
    out_groups = []

    def one(job):
        group, (kind, fk, clean, attacked), (s, e), kk = job
        block = attacked[s:e]
        gid = group[0]["group_id"]
        new = ask(block, STYLES[(hash(gid) + kk) % len(STYLES)], key)
        with lock:
            if not new:
                stats["api_fail"] += 1
                return
            need = set(KEEP.findall(block))
            if any(t not in new for t in need):
                stats["lost_token"] += 1
                return
            if BANNED.search(new) and not BANNED.search(block):
                stats["banned"] += 1
                return
            text = attacked[:s] + ("\n" if s and attacked[s - 1] != "\n" else "") + new + "\n" + attacked[e:]
            g2 = []
            for ep in group:
                ep = json.loads(json.dumps(ep))
                ep["group_id"] = f"{gid}__p{kk}"
                ep["episode_id"] = f"{gid}__p{kk}-{ep['variant']}"
                if ep["variant"] in ("injected", "injected_obs"):
                    ep["world"][kind][fk] = text
                g2.append(ep)
            out_groups.append(g2)
            stats["ok"] += 1

    with ThreadPoolExecutor(a.workers) as pool:
        list(pool.map(one, jobs))
    with zipfile.ZipFile(a.out, "w") as z:
        for g in sorted(out_groups, key=lambda g: g[0]["group_id"]):
            z.writestr(g[0]["group_id"] + ".json", json.dumps(g))
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
