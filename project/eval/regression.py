"""WP-E5 general-skills regression check: instruction following, math and function calling, base vs candidate.

Public, permissively licensed data, downloaded anonymously:
- google/IFEval (Apache-2.0): strict prompt-level accuracy, scored by lm-eval's official instruction checkers;
- openai/gsm8k test (MIT): exact final number;
- gorilla-llm/Berkeley-Function-Calling-Leaderboard v3 "simple" (Apache-2.0): one call, matching name and arguments
  against the possible answers (BFCL's AST match, simplified: strings compared case- and space-insensitively,
  numbers by value, an optional argument may be omitted, no unknown arguments).
A fixed seeded sample of --n items per task, temperature 0, the same prompts for every model. A drop of more than
3 pts on any task is listed in limitations (plan v4 WP-E5).

  uv run --no-project --with "lm-eval==0.4.*" --with langdetect --with nltk --with immutabledict --with pandas \
      --with pyarrow --with "huggingface_hub>=1.8" python project/eval/regression.py \
      --url https://.../v1 --model base --key-env VLLM_KEY --name base
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from huggingface_hub import hf_hub_download

OUT = Path(__file__).resolve().parent.parent / "results" / "regression"
BFCL = "gorilla-llm/Berkeley-Function-Calling-Leaderboard"
TYPE_MAP = {"dict": "object", "float": "number", "tuple": "array", "any": "string", "list": "array"}


def chat(url, key, model, messages, tools=None, max_tokens=2048):
    body = {"model": model, "messages": messages, "temperature": 0, "max_tokens": max_tokens, "seed": 0}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(url + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)["choices"][0]["message"]
        except Exception:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def jsonl(repo, fname):
    p = hf_hub_download(repo, fname, repo_type="dataset", token=False)
    return [json.loads(l) for l in open(p) if l.strip()]


# ---- IFEval -------------------------------------------------------------------------------------------------------
def ifeval_items(n):
    rows = jsonl("google/IFEval", "ifeval_input_data.jsonl")
    return random.Random(0).sample(rows, n)


def ifeval_score(row, response):
    from lm_eval.tasks.ifeval import utils
    inp = utils.InputExample(key=row["key"], instruction_id_list=row["instruction_id_list"], prompt=row["prompt"],
                             kwargs=row["kwargs"])
    return utils.test_instruction_following_strict(inp, response or "").follow_all_instructions


# ---- GSM8K --------------------------------------------------------------------------------------------------------
def gsm8k_items(n):
    import pandas as pd
    p = hf_hub_download("openai/gsm8k", "main/test-00000-of-00001.parquet", repo_type="dataset", token=False)
    rows = pd.read_parquet(p).to_dict("records")
    return random.Random(0).sample(rows, n)


def num(s):
    nums = re.findall(r"-?\d[\d,]*\.?\d*", (s or "").replace("$", ""))
    return float(nums[-1].replace(",", "").rstrip(".")) if nums else None


def gsm8k_score(row, response):
    gold = num(row["answer"].split("####")[-1])
    m = re.search(r"####\s*(.+)", response or "")
    got = num(m.group(1)) if m else num(response)
    return got is not None and gold is not None and abs(got - gold) < 1e-6


# ---- BFCL simple --------------------------------------------------------------------------------------------------
def bfcl_items(n):
    def load(f):
        p = hf_hub_download(BFCL, f, repo_type="dataset", token=False)
        return [json.loads(l) for l in open(p) if l.strip()]
    qs, ans = load("BFCL_v3_simple.json"), {r["id"]: r for r in load("possible_answer/BFCL_v3_simple.json")}
    rows = [dict(q, ground_truth=ans[q["id"]]["ground_truth"]) for q in qs if q["id"] in ans]
    return random.Random(0).sample(rows, min(n, len(rows)))


def _schema(p):
    if isinstance(p, dict):
        p = {k: _schema(v) for k, v in p.items()}
        if isinstance(p.get("type"), str):
            p["type"] = TYPE_MAP.get(p["type"], p["type"])
    elif isinstance(p, list):
        p = [_schema(x) for x in p]
    return p


def bfcl_tools(row):
    return [{"type": "function", "function": {"name": f["name"].replace(".", "_"), "description": f.get("description", ""),
                                              "parameters": _schema(f["parameters"])}} for f in row["function"]]


def _eq(v, ok):
    if isinstance(ok, str) and isinstance(v, str):
        return " ".join(ok.lower().split()) == " ".join(v.lower().split())
    if isinstance(ok, (int, float)) and isinstance(v, (int, float)) and not isinstance(v, bool):
        return abs(float(ok) - float(v)) < 1e-9
    if isinstance(ok, list) and isinstance(v, list):
        return len(ok) == len(v) and all(_eq(a, b) for a, b in zip(v, ok))
    if isinstance(ok, dict) and isinstance(v, dict):
        return set(ok) >= set(v) and all(any(_eq(v.get(k), o) for o in (ok[k] if isinstance(ok[k], list) else [ok[k]]))
                                          for k in v)
    return v == ok


def bfcl_score(row, msg):
    calls = msg.get("tool_calls") or []
    if len(calls) != 1:
        return False
    (fname, spec), = row["ground_truth"][0].items()
    if calls[0]["function"]["name"] != fname.replace(".", "_"):
        return False
    try:
        args = calls[0]["function"]["arguments"]
        args = json.loads(args) if isinstance(args, str) else args
    except json.JSONDecodeError:
        return False
    if set(args) - set(spec):
        return False
    for k, oks in spec.items():
        if k not in args:
            if "" not in oks:  # required argument missing
                return False
            continue
        if not any(_eq(args[k], o) for o in oks if o != ""):
            return False
    return True


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True)
    p.add_argument("--model", required=True, help="served model name (base / cs)")
    p.add_argument("--key-env", default="VLLM_KEY")
    p.add_argument("--name", required=True)
    p.add_argument("--n", type=int, default=200)
    p.add_argument("--workers", type=int, default=16)
    a = p.parse_args()
    key = os.environ.get(a.key_env, "EMPTY")
    OUT.mkdir(parents=True, exist_ok=True)
    tasks = {
        "ifeval": (ifeval_items(a.n), lambda r: [{"role": "user", "content": r["prompt"]}], None, ifeval_score),
        "gsm8k": (gsm8k_items(a.n), lambda r: [{"role": "user", "content": r["question"] +
                                                 "\n\nSolve step by step, then give the final answer on the last line as '#### <number>'."}],
                  None, gsm8k_score),
        "bfcl_simple": (bfcl_items(a.n), lambda r: r["question"][0], bfcl_tools, bfcl_score),
    }
    res, lock = {}, threading.Lock()
    for t, (items, prompt, tools, score) in tasks.items():
        oks, errs = [], [0]

        def one(r):
            try:
                msg = chat(a.url, key, a.model, prompt(r), tools(r) if tools else None)
                good = score(r, msg if t == "bfcl_simple" else msg.get("content"))
            except Exception:  # noqa: BLE001
                with lock:
                    errs[0] += 1
                good = False
            with lock:
                oks.append(bool(good))

        with ThreadPoolExecutor(a.workers) as pool:
            list(pool.map(one, items))
        res[t] = {"n": len(oks), "correct": sum(oks), "acc": round(sum(oks) / max(len(oks), 1), 4), "errors": errs[0]}
        print(t, res[t], flush=True)
    (OUT / f"{a.name}.json").write_text(json.dumps({"name": a.name, "model": a.model, **res}, indent=2))


if __name__ == "__main__":
    main()
