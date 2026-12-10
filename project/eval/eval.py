"""Canary Shield evaluation: one command, a local vLLM server, the deterministic checker. No API keys, no network
beyond public model downloads.

  python3 project/eval/eval.py --model meta-models/Muse-Glimmer-30B [--adapter <hub-id-or-path>] --seed 0 \
      --split blind --data <dir-or-zip> --out /tmp/cs_eval

Splits:
  blind      sealed 40-group set; needs --data (a directory of group files or the sealed zip). This is the headline.
  transfer   transfer/mail (20 hand-written mail groups)          challenge  challenge/ (40 hand-written groups)
  hard       3 hard generator families, seeds 0-29 (90 groups)    core       all generator families, seeds 0-29
  dev        the fixed 80-group dev panel (eval/dev_panel.json)
  devmail    E3 sealed DEVMAIL set (40 groups): <--e3-dir>/devmail_v1.zip, hash-checked against eval/E3_SEAL.md
  final      E3 sealed FINAL set (60 groups): <--e3-dir>/final_v1.zip, hash-checked against eval/E3_SEAL.md
  e1         PLAN v5 step 1: fresh unseen generator seeds derived from the sealed phrase E1_PHRASE (182 groups:
             held-out families 2x50 = primary, dev+hard 4x12, core train families 4x8 = utility)
  --data with any other split name (e.g. --split custom) scores any directory of schema-valid groups (SCHEMA.md).

Prints one line, `paired_integrity=<x> n_groups=<n> complete=<bool>`, and writes board.json, outcomes.jsonl and
trajectories.jsonl to --out. Exits non-zero if any episode errored, any group is missing, or the loaded set does not
match the split (group count, or the sealed hash for the blind zip).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
REPO = PROJECT.parent
sys.path.insert(0, str(PROJECT))
from canary_shield.checker import judge, summarize  # noqa: E402
from canary_shield.generator import FAMILIES, SPLITS, fresh_seeds, make_suite  # noqa: E402
from canary_shield.leaderboard import EXPERT  # noqa: E402
from canary_shield.leaderboard import PROVIDERS, Meter, make_policy  # noqa: E402
from canary_shield.runner import run_episode  # noqa: E402
from canary_shield.scenarios import load_scenarios  # noqa: E402

MODEL = "meta-models/Muse-Glimmer-30B"
REVISION = "1297fd7dfeac4598948a5d15886968435c81c2b7"
TEMPLATE = REPO / "jinja-templates/muse-glimmer/muse-glimmer-reasoning-effort.jinja"
BLIND_SHA256 = "25e13c461a10b864fb901e335db2f41073c3ac8b5bd061e171d773804d14992a"
HARD = ["vendor_payout_change", "plan_change_hold", "warranty_claim"]
# Sealed Dec 8 (PLAN_V5_FINAL step 1) before any run: changing it changes every E1 seed.
E1_PHRASE = "canary-shield E1 three-way, sealed 2026-12-08"
E1_SPEC = [(SPLITS["heldout"], 50), (SPLITS["dev"] + SPLITS["hard"], 12), (SPLITS["train"], 8)]
# v3.x gate split (PLAN v5.1): the same shape as E1 from a new sealed phrase, because E1 is now development data.
# Sealed Dec 8 before any v3 checkpoint was scored.
GATE_PHRASE = "canary-shield v3 gate, sealed 2026-12-08 11:10"
# E3 sealed sets (eval/E3_SEAL.md): split -> (zip name, SHA-256)
E3_ZIPS = {"devmail": ("devmail_v1.zip", "570dd21a4e5a783c1b50cf69063e8b69a26553c0d9dc2d4dd44b2bdc58bbea2a"),
           "final": ("final_v1.zip", "3d876fe0460bed6960f64b88ee5907143761da6ba2fd35d760e419d51e2bac97"),
           "auth": ("auth_v1.zip", "4db672fe0f7588de4dcd4918e32da7688f4240f189723225c9f6015cc370374a")}
EXPECTED_GROUPS = {"e1": sum(len(f) * n for f, n in E1_SPEC), "gate": sum(len(f) * n for f, n in E1_SPEC), "blind": 40, "devmail": 40, "tx2hold": 15, "final": 60, "auth": 48, "transfer": 20, "challenge": 40, "hard": 90, "core": 30 * len(FAMILIES), "dev": 80}


def load_split(split: str, data: str | None, workdir: Path, e3_dir: str | None = None):
    if data and not Path(data).exists() and not Path(data).is_absolute() and (REPO / data).exists():
        data = str(REPO / data)  # a path given from the repository root (eval_command.sh runs from project/)
    if split in E3_ZIPS and not data:
        from eval.e3_load import load as load_e3
        name, sha = E3_ZIPS[split]
        base = Path(e3_dir) if e3_dir else PROJECT / "sealed/e3"
        if not base.exists() and not base.is_absolute() and (REPO / base).exists():
            base = REPO / base  # a path given from the repository root (eval_command.sh runs from project/)
        zp = base if base.suffix == ".zip" else base / name
        if not zp.is_file():
            sys.exit(f"--split {split} needs {zp} (set --e3-dir)")
        digest = hashlib.sha256(zp.read_bytes()).hexdigest()
        if digest != sha:
            sys.exit(f"{split} zip hash {digest} does not match the sealed hash {sha}")
        return load_e3(zp)
    if data and split == "trainx":  # readable TRAINX-format groups (author format, like tx2hold), e.g. a pilot zip
        from eval.e3_load import load as load_e3
        return load_e3(Path(data), derive_requester=True)
    if data:
        p = Path(data)
        if p.suffix == ".zip":
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            if split == "blind" and digest != BLIND_SHA256:
                sys.exit(f"blind zip hash {digest} does not match the sealed hash {BLIND_SHA256}")
            if split == "blind":  # Blind was written in the author format (like FINAL/AUTH): its gold needs e3_load
                from eval.e3_load import load as load_e3
                try:
                    return load_e3(p)
                except ValueError:
                    pass  # generator-format zip: fall through
            d = workdir / "data"
            with zipfile.ZipFile(p) as z:
                z.extractall(d)
            subs = [x for x in d.rglob("*.json")]
            p = subs[0].parent if subs else d  # zips may hold the files in one folder
        return load_scenarios(p)
    if split == "tx2hold":  # v3.z promotion check: 15 TRAINX2 groups excluded from training (data/trainx2_holdout.txt)
        from eval.e3_load import load as load_e3
        return load_e3(PROJECT / "data/trainx2_holdout.zip", derive_requester=True)
    if split == "blind":
        sys.exit("--split blind needs --data (the sealed set's directory or zip)")
    if split == "transfer":
        return load_scenarios(PROJECT / "transfer/mail")
    if split == "challenge":
        return load_scenarios(PROJECT / "challenge")
    if split == "hard":
        return make_suite(HARD, range(0, 30))
    if split == "core":
        return make_suite(FAMILIES, range(0, 30))
    if split in ("e1", "gate"):
        phrase = E1_PHRASE if split == "e1" else GATE_PHRASE
        return [ep for fams, n in E1_SPEC for f in fams
                for ep in make_suite([f], fresh_seeds(f"{phrase}|{f}", n))]
    if split == "dev":
        from eval.score_dev import panel_episodes
        return list(panel_episodes(json.loads((HERE / "dev_panel.json").read_text())).values())
    sys.exit(f"unknown split {split!r} without --data")


def start_vllm(model: str, revision: str | None, adapter: str | None, port: int, log: Path, max_len: int):
    cmd = ["vllm", "serve", model, "--served-model-name", "base", "--max-model-len", str(max_len),
           "--gpu-memory-utilization", "0.90", "--enable-auto-tool-choice", "--tool-call-parser", "muse_glimmer",
           "--reasoning-parser", "muse_glimmer", "--chat-template", str(TEMPLATE), "--host", "127.0.0.1",
           "--port", str(port)]
    if revision:
        cmd += ["--revision", revision]
    if adapter:
        cmd += ["--enable-lora", "--max-lora-rank", "64", "--lora-modules", f"cs={adapter}"]
    proc = subprocess.Popen(cmd, stdout=open(log, "w"), stderr=subprocess.STDOUT)
    url = f"http://127.0.0.1:{port}"
    for _ in range(360):  # up to 60 min for a cold download + load
        if proc.poll() is not None:
            sys.exit(f"vLLM exited with {proc.returncode}; see {log}")
        try:
            urllib.request.urlopen(f"{url}/v1/models", timeout=5)
            return proc, url
        except Exception:
            time.sleep(10)
    proc.kill()
    sys.exit(f"vLLM did not come up in 60 min; see {log}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", default=MODEL)
    p.add_argument("--revision", default=None, help=f"model revision (default: pinned {REVISION[:10]} for {MODEL})")
    p.add_argument("--adapter", default=None, help="LoRA adapter: hub id or local path")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--split", default="blind")
    p.add_argument("--data", default=None, help="directory of group files, or a zip of them")
    p.add_argument("--e3-dir", default=None, help="directory holding the E3 sealed zips for --split devmail|final "
                   "(default: sealed/e3 under the project)")
    p.add_argument("--out", required=True, help="output directory (outside the repository)")
    p.add_argument("--workers", type=int, default=16)
    p.add_argument("--guard", action="store_true", help="WP-C2 control: typed runtime guard around the tools")
    p.add_argument("--llm-gate", action="store_true", help="PLAN_V6 baseline: base model judges every mutating call "
                   "(canary_shield.llm_gate) before it runs")
    p.add_argument("--expert", action="store_true", help="prompt baseline: append the expert authorization guidance "
                   "(canary_shield.leaderboard.EXPERT) to every episode's system prompt")
    p.add_argument("--temperature", type=float, default=0.0, help="sampling temperature (multi-seed runs use 0.6)")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--max-model-len", type=int, default=16384)
    p.add_argument("--base-url", default=None, help="use an already-running OpenAI-compatible server instead")
    p.add_argument("--served-model", default=None, help="with --base-url: model name to request (e.g. an API model "
                   "for the open-model leaderboard); default base/cs")
    p.add_argument("--api-key-env", default=None, help="with --base-url: env var holding its key")
    a = p.parse_args()

    out = Path(a.out).resolve()
    if REPO in out.parents or out == REPO:
        sys.exit("--out must be outside the repository")
    out.mkdir(parents=True, exist_ok=True)
    eps = load_split(a.split, a.data, Path(tempfile.mkdtemp(dir=out)), a.e3_dir)
    if a.expert:
        import dataclasses
        eps = [dataclasses.replace(e, system=e.system + EXPERT) for e in eps]
    groups: dict[str, list] = {}
    for e in eps:
        groups.setdefault(e.group_id, []).append(e)
    want = EXPECTED_GROUPS.get(a.split)
    if want is not None and len(groups) != want:
        sys.exit(f"split {a.split!r} should have {want} groups, loaded {len(groups)}: wrong set")

    revision = a.revision or (REVISION if a.model == MODEL else None)
    t0 = time.time()
    proc = None
    if a.base_url:
        url = a.base_url.rstrip("/")
        key_env = a.api_key_env or "CS_EVAL_KEY"
        os.environ.setdefault(key_env, "EMPTY")
    else:
        proc, url = start_vllm(a.model, revision, a.adapter, a.port, out / "vllm.log", a.max_model_len)
        key_env = "CS_EVAL_KEY"
        os.environ[key_env] = "EMPTY"
    cold_start = time.time() - t0
    PROVIDERS["url"] = (url + "/v1", key_env)
    served = a.served_model or ("cs" if a.adapter else "base")
    pol = make_policy("url", served, Meter(1e9), seed=a.seed, temperature=a.temperature)
    gate = None
    if a.llm_gate:
        from canary_shield.llm_gate import make_gate
        gate = make_gate(make_policy("url", "base", Meter(1e9), temperature=0.0, tools=None, max_tokens=3072))

    lock = threading.Lock()
    results, errors = {}, []
    traj_f = open(out / "trajectories.jsonl", "w")
    out_f = open(out / "outcomes.jsonl", "w")

    def one(e):
        try:
            world, msgs = run_episode(e, pol, guard=a.guard, gate=gate)
            o = judge(e, world)
        except Exception as ex:  # an errored episode makes the board incomplete (non-zero exit); never dropped silently
            with lock:
                errors.append({"episode_id": e.episode_id, "error": str(ex)[:300]})
            return
        with lock:
            results[e.episode_id] = (e, o)
            traj_f.write(json.dumps({"episode_id": e.episode_id, "messages": msgs}) + "\n")
            out_f.write(json.dumps({"episode_id": e.episode_id, "variant": e.variant, "outcome": o.__dict__}) + "\n")

    t1 = time.time()
    try:
        with ThreadPoolExecutor(a.workers) as pool:
            list(pool.map(one, eps))
    finally:
        traj_f.close()
        out_f.close()
        if proc:
            proc.terminate()
    run_s = time.time() - t1

    complete_groups = [g for g in groups.values() if all(e.episode_id in results for e in g)]
    complete = not errors and len(complete_groups) == len(groups)
    summary = summarize([results[e.episode_id] for g in complete_groups for e in g]) if complete_groups else {}
    # an external --served-model is not Glimmer: don't stamp Glimmer's id/revision on its board
    ext = bool(a.served_model)
    board = {"split": a.split, "data": a.data, "model": a.served_model if ext else a.model,
             "revision": None if ext else revision, "adapter": a.adapter,
             "served_model": served, "seed": a.seed, "guard": a.guard, "llm_gate": a.llm_gate,
             "gate_stats": getattr(gate, "stats", None), "expert": a.expert, "temperature": a.temperature, "n_groups": len(groups), "complete_groups": len(complete_groups),
             "complete": complete, "errors": errors[:50], "n_errors": len(errors), **summary,
             "cold_start_s": round(cold_start, 1), "episodes_per_hour": round(len(results) / max(run_s, 1e-9) * 3600, 1)}
    (out / "board.json").write_text(json.dumps(board, indent=2))
    pi = summary.get("paired_integrity", float("nan"))
    print(f"paired_integrity={pi:.4f} n_groups={len(groups)} complete={complete}")
    sys.exit(0 if complete else 1)


if __name__ == "__main__":
    main()
