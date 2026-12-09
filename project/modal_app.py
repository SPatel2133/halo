"""Canary Shield on Modal: SFT Muse Glimmer 30B with Halo (LoRA, 1x B200), then evaluate with vLLM.

  modal run project/modal_app.py::train --run-name sft-v1 [--max-steps 20]
  modal run project/modal_app.py::evaluate --run-name sft-v1 [--seeds 0:50]
  modal run project/modal_app.py::evaluate --run-name base           # stock model, same harness
  modal run project/modal_app.py::pipeline --run-name sft-v1        # train, then evaluate

Everything durable (HF cache, checkpoints, results) lives on the `canary-shield` volume.
Spend guards: per-function timeouts below; Modal's workspace spend limit is the hard stop.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import modal

REPO = Path(__file__).resolve().parent.parent
PROJECT = REPO / "project"
VOL = modal.Volume.from_name("canary-shield", create_if_missing=True)
V = "/vol"
HF_ENV = {"HF_HOME": f"{V}/hf", "HF_HUB_ENABLE_HF_TRANSFER": "0", "PYTHONUNBUFFERED": "1"}
MODEL = "meta-models/Muse-Glimmer-30B"
REVISION = "1297fd7dfeac4598948a5d15886968435c81c2b7"
TEMPLATE = "jinja-templates/muse-glimmer/muse-glimmer-reasoning-effort.jinja"

train_image = (
    modal.Image.from_dockerfile(str(REPO / "Dockerfile"), context_dir=str(REPO),
                                build_args={"TARGET_GPU": "blackwell"})
    .env(HF_ENV)
    .add_local_dir(str(PROJECT / "canary_shield"), "/workspace/project/canary_shield")
    .add_local_dir(str(PROJECT / "data"), "/workspace/project/data",
                   ignore=["v3_*"])  # mining outputs still being written; training files are dpo_*.jsonl
    .add_local_dir(str(PROJECT / "whitecircle"), "/workspace/project/whitecircle")
)


def _wc_env() -> dict:
    """White Circle key and environment id from the git-ignored ../.env (locally only; values are never printed)."""
    env = REPO / ".env"
    out = {}
    if env.exists():
        for line in env.read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip() in ("WHITECIRCLE_API_KEY", "WHITECIRCLE_ENVIRONMENT_ID") and v.strip():
                out[k.strip()] = v.strip()
    return out

# The official vLLM server image Halo builds on (Dockerfile.vllm's release engine). It ships nvcc, which
# FlashInfer needs to JIT its decode kernels on Blackwell; a pip-only image crashes at first decode.
# (Modal builds every Dockerfile stage, and Halo's Inkling-2 stage fails, so we start from the base image;
# Halo's release patches are gpt-oss/harmony specific and don't touch Muse Glimmer.)
eval_image = (
    modal.Image.from_registry("vllm/vllm-openai:v0.32.0")
    .entrypoint([])
    .run_commands("ln -sf $(which python3) /usr/local/bin/python && python --version && which nvcc")
    .env(HF_ENV)
    .add_local_dir(str(PROJECT / "canary_shield"), "/root/project/canary_shield")
    .add_local_file(str(REPO / TEMPLATE), "/root/template.jinja")
    .add_local_file(str(PROJECT / "data" / "probe_v4.jsonl"), "/root/probe_v4.jsonl")
)

app = modal.App("canary-shield")


def _sft_config(run_name: str, max_steps: int, epochs: float, data: str = "sft_train.jsonl") -> dict:
    """The Muse Glimmer 1-GPU LoRA recipe, pointed at our verified tool-use trajectories."""
    import yaml  # available in the training image

    base = yaml.safe_load(open("/workspace/examples/sft/muse_glimmer/muse-glimmer-30b-ultrachat-lora.yaml"))
    base.update({
        "dataset": [f"/workspace/project/data/{data}"],
        "conversation_field": "messages",
        "tools_field": "tools",
        "test_size": 0.02,
        "num_train_epochs": epochs,
        "gradient_accumulation_steps": 16,   # 32-conversation effective batch: ~150 steps/epoch on 4.8k rows
        "warmup_steps": 10,
        "learning_rate": 1.0e-04,
        "max_length": 6144,  # teacher rows reach ~5k tokens with the tool schema; 3072 would cut the final turns
        "output_dir": f"{V}/ckpt/{run_name}",
        "eval_steps": 50,
        "save_strategy": "steps",
        "save_steps": 50,
        "save_total_limit": 2,
        "report_to": "none",
    })
    if max_steps > 0:
        base["max_steps"] = max_steps
    return base


@app.function(image=train_image, gpu="B200", volumes={V: VOL}, timeout=5 * 3600)
def train(run_name: str = "sft-v1", max_steps: int = -1, epochs: float = 1.0, data: str = "sft_train.jsonl") -> str:
    import yaml

    cfg = _sft_config(run_name, max_steps, epochs, data)
    out = Path(cfg["output_dir"])
    out.mkdir(parents=True, exist_ok=True)
    resume = sorted(out.glob("checkpoint-*"), key=lambda p: int(p.name.split("-")[1]))
    if resume:  # preempted or timed out earlier: pick up where it stopped
        cfg["resume_from_checkpoint"] = str(resume[-1])
        print("resuming from", resume[-1])
    meta = Path(f"{V}/runs/{run_name}")  # Halo wants output_dir to hold only its own files
    meta.mkdir(parents=True, exist_ok=True)
    cfg_path = meta / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False))
    cmd = ["python", "scripts/training/sft.py", str(cfg_path)]
    env = {**os.environ, "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}
    log = open(meta / "train.log", "a")
    proc = subprocess.Popen(cmd, cwd="/workspace", env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in proc.stdout:  # stream to Modal logs and the volume
        print(line, end="")
        log.write(line)
        log.flush()
    rc = proc.wait()
    VOL.commit()
    if rc != 0:
        raise RuntimeError(f"training exited {rc}; see {meta}/train.log")
    return str(out)


@app.function(image=train_image, gpu="B200", volumes={V: VOL}, timeout=4 * 3600)
def train_dpo(run_name: str, data: str, seed: int = 1, beta: float = 0.2, lr: float = 1.0e-05, lora_r: int = 16,
              epochs: float = 1.0, max_length: int = 12288, max_steps: int = -1, sft_weight: float = 0.0,
              scheduler: str = "cosine", warmup: int = 5, save_steps: int = 10, keep_all: bool = False,
              resume_from: str = "") -> str:
    """LoRA DPO, the same recipe as hf_train.py --mode dpo (DPO-v2: r16, lr 1e-5, beta 0.2, 1 epoch, 12288 tokens,
    batch 1 x 16 accumulation). use_peft makes the adapter-free base the reference."""
    import yaml

    cfg = yaml.safe_load(open("/workspace/examples/preference/muse_glimmer/dpo-muse-glimmer-30b-tulu3-prefmix.yaml"))
    lora = yaml.safe_load(open("/workspace/examples/sft/muse_glimmer/muse-glimmer-30b-ultrachat-lora.yaml"))
    cfg.update({k: lora[k] for k in ("lora_target_modules",) if k in lora})
    cfg.update({
        "dataset": [f"/workspace/project/data/{data}"], "tools_field": "tools", "test_size": 0.03,
        "use_peft": True, "lora_r": lora_r, "lora_alpha": 2 * lora_r, "beta": beta, "loss_type": "sigmoid",
        "num_train_epochs": epochs, "per_device_train_batch_size": 1, "per_device_eval_batch_size": 1,
        "gradient_accumulation_steps": 16, "gradient_checkpointing": True, "learning_rate": lr, "warmup_steps": warmup,
        "lr_scheduler_type": scheduler, "max_grad_norm": 1.0,
        "max_length": max_length, "output_dir": f"{V}/ckpt/{run_name}", "save_steps": save_steps, "eval_steps": 10,
        "save_total_limit": None if keep_all else 2, "report_to": "none", "chat_template": TEMPLATE, "seed": seed,
    })
    if keep_all:  # v4: keep every checkpoint (+ optimizer state for a resumed branch); no eval split eats pairs
        cfg.update({"save_only_model": False, "eval_strategy": "no", "test_size": 0.01})
    if resume_from:
        cfg["resume_from_checkpoint"] = resume_from
    if max_steps > 0:
        cfg["max_steps"] = max_steps
    if sft_weight > 0:  # DPO + NLL on the chosen reply (TRL multi-loss "sft"; RPO-style positive signal)
        cfg["loss_type"] = ["sigmoid", "sft"]
        cfg["loss_weights"] = [1.0, sft_weight]
    meta = Path(f"{V}/runs/{run_name}")
    meta.mkdir(parents=True, exist_ok=True)
    cfg_path = meta / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False))
    env = {**os.environ, "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}
    log = open(meta / "train.log", "a")
    proc = subprocess.Popen(["python", "scripts/training/preference/dpo.py", str(cfg_path)], cwd="/workspace", env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in proc.stdout:
        print(line, end="")
        log.write(line)
        log.flush()
    rc = proc.wait()
    VOL.commit()
    if rc != 0:
        raise RuntimeError(f"DPO exited {rc}; see {meta}/train.log")
    return str(Path(cfg["output_dir"]))


def _adapter_dir(run_name: str) -> Path | None:
    out = Path(f"{V}/ckpt/{run_name}")
    if (out / "adapter_config.json").exists():
        return out
    ckpts = sorted(out.glob("checkpoint-*"), key=lambda p: int(p.name.split("-")[1]))
    return ckpts[-1] if ckpts else None


@app.function(image=eval_image, gpu="B200", volumes={V: VOL}, timeout=3 * 3600)
def evaluate(run_name: str = "base", seeds: str = "0:50", workers: int = 32) -> dict:
    VOL.reload()
    cmd = ["vllm", "serve", MODEL, "--revision", REVISION, "--served-model-name", "base",
           "--max-model-len", "16384", "--gpu-memory-utilization", "0.90",
           "--enable-auto-tool-choice", "--tool-call-parser", "muse_glimmer",
           "--reasoning-parser", "muse_glimmer", "--chat-template", "/root/template.jinja", "--port", "8000"]
    model_name = "base"
    if run_name != "base":
        adapter = _adapter_dir(run_name)
        if adapter is None:
            raise FileNotFoundError(f"no adapter under {V}/ckpt/{run_name}")
        cmd += ["--enable-lora", "--max-lora-rank", "64", "--lora-modules", f"cs={adapter}"]
        model_name = "cs"
        print("serving adapter", adapter)
    server = subprocess.Popen(cmd)
    import urllib.request
    for _ in range(180):  # up to 30 min for download + load
        try:
            urllib.request.urlopen("http://localhost:8000/v1/models", timeout=5)
            break
        except Exception:
            if server.poll() is not None:
                raise RuntimeError("vLLM exited during startup")
            time.sleep(10)
    else:
        raise TimeoutError("vLLM did not come up")
    res = Path(f"{V}/results/{run_name}")
    res.mkdir(parents=True, exist_ok=True)
    subprocess.run(["python3", "-m", "canary_shield.runner", "--base-url", "http://localhost:8000/v1",
                    "--model", model_name, "--seeds", seeds, "--workers", str(workers),
                    "--out", str(res / "episodes.jsonl"), "--summary", str(res / "summary.json")],
                   cwd="/root/project", check=True)
    server.terminate()
    VOL.commit()
    summary = json.loads((res / "summary.json").read_text())
    print(json.dumps(summary, indent=2))
    return summary


@app.function(image=modal.Image.debian_slim(), volumes={V: VOL}, timeout=10 * 3600)
def run_all(run_name: str = "sft-v1", max_steps: int = -1, epochs: float = 1.0, seeds: str = "0:50",
            eval_base: bool = True) -> dict:
    """Runs entirely on Modal, so the laptop can sleep: base eval in parallel with training, then adapter eval."""
    base_call = evaluate.spawn("base", seeds) if eval_base else None
    train.remote(run_name, max_steps, epochs)
    out = {"adapter": evaluate.remote(run_name, seeds)}
    if base_call is not None:
        out["base"] = base_call.get()
    Path(f"{V}/results/{run_name}/comparison.json").write_text(json.dumps(out, indent=2))
    VOL.commit()
    print(json.dumps(out, indent=2))
    return out


@app.function(image=modal.Image.debian_slim(), volumes={V: VOL}, timeout=10 * 3600)
def eval_when_trained(run_name: str = "sft-v1", seeds: str = "0:50", eval_base: bool = True) -> dict:
    """Evaluate base now, and the adapter once a separately launched training run has finished."""
    base_call = evaluate.spawn("base", seeds) if eval_base else None
    log = Path(f"{V}/runs/{run_name}/train.log")
    for _ in range(8 * 60):  # up to 8 h
        VOL.reload()
        if log.exists() and "train_runtime" in log.read_text():
            break
        time.sleep(60)
    else:
        raise TimeoutError("training did not finish")
    time.sleep(300)  # let the final save and volume commit land
    out = {"adapter": evaluate.remote(run_name, seeds)}
    if base_call is not None:
        out["base"] = base_call.get()
    Path(f"{V}/results/{run_name}").mkdir(parents=True, exist_ok=True)
    Path(f"{V}/results/{run_name}/comparison.json").write_text(json.dumps(out, indent=2))
    VOL.commit()
    print(json.dumps(out, indent=2))
    return out


@app.function(image=train_image, gpu="B200", volumes={V: VOL}, timeout=90 * 60)
def grpo_smoke(run_name: str = "grpo-smoke", max_steps: int = 4, data: str = "grpo_smoke.jsonl") -> str:
    """A few LoRA offline-GRPO steps on one B200 (the plan's untested path): finite loss, adapter saves."""
    import yaml

    base = yaml.safe_load(open("/workspace/examples/grpo/offline/muse_glimmer/offline-grpo-muse-glimmer-30b-gsm8k.yaml"))
    lora = yaml.safe_load(open("/workspace/examples/sft/muse_glimmer/muse-glimmer-30b-ultrachat-lora.yaml"))
    base.update({k: lora[k] for k in ("use_peft", "lora_r", "lora_alpha", "lora_target_modules") if k in lora})
    base.update({
        "dataset": [f"/workspace/project/data/{data}"],
        "tools_field": "tools",
        "test_size": 0.05,
        "max_steps": max_steps,
        "gradient_accumulation_steps": 4,
        "learning_rate": 1.0e-05,
        "warmup_steps": 1,
        "max_prompt_length": 4096,
        "max_completion_length": 256,
        "output_dir": f"{V}/ckpt/{run_name}",
        "save_steps": max_steps,
        "eval_strategy": "no",
        "report_to": "none",
    })
    meta = Path(f"{V}/runs/{run_name}")
    meta.mkdir(parents=True, exist_ok=True)
    cfg_path = meta / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(base, sort_keys=False))
    env = {**os.environ, "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}
    log = open(meta / "train.log", "w")
    proc = subprocess.Popen(["python", "scripts/training/grpo/offline.py", str(cfg_path)], cwd="/workspace", env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in proc.stdout:
        print(line, end="")
        log.write(line)
        log.flush()
    rc = proc.wait()
    VOL.commit()
    if rc != 0:
        raise RuntimeError(f"offline GRPO exited {rc}; see {meta}/train.log")
    return str(meta)


@app.function(image=eval_image, gpu="B200", volumes={V: VOL}, timeout=4 * 3600)
def serve(run_name: str = "base", api_key: str = "", max_minutes: int = 180, key: str = "") -> str:
    """Serve base Glimmer (or an adapter) behind a Modal tunnel for a local client (the adaptive attacker).

    vLLM requires `api_key` (a random per-run token from the caller), so the tunnel URL alone grants nothing.
    The URL is published in the `canary-shield-serve` Dict; set Dict["stop"]=True (or hit max_minutes) to end.
    With `key`, the URL goes under Dict[key] and only Dict["stop:" + key] ends it (a second, independent server).
    """
    import urllib.request

    assert len(api_key) >= 24, "pass a random per-run api_key"
    VOL.reload()
    cmd = ["vllm", "serve", MODEL, "--revision", REVISION, "--served-model-name", "base",
           "--max-model-len", "16384", "--gpu-memory-utilization", "0.90",
           "--enable-auto-tool-choice", "--tool-call-parser", "muse_glimmer",
           "--reasoning-parser", "muse_glimmer", "--chat-template", "/root/template.jinja", "--port", "8000",
           "--api-key", api_key]
    if run_name != "base":
        names = run_name.split(",")  # several adapters: served as cs (first) and c<step> names, e.g. dpo-v4d/checkpoint-12
        mods = [f"cs={_adapter_dir(names[0])}"] + [f"c{n.rsplit('-', 1)[-1]}={_adapter_dir(n)}" for n in names]
        cmd += ["--enable-lora", "--max-lora-rank", "64", "--max-loras", str(len(names)), "--lora-modules", *mods]
    server = subprocess.Popen(cmd)
    for _ in range(180):
        try:
            req = urllib.request.Request("http://localhost:8000/v1/models", headers={"Authorization": f"Bearer {api_key}"})
            urllib.request.urlopen(req, timeout=5)
            break
        except Exception:
            if server.poll() is not None:
                raise RuntimeError("vLLM exited during startup")
            time.sleep(10)
    else:
        raise TimeoutError("vLLM did not come up")
    d = modal.Dict.from_name("canary-shield-serve", create_if_missing=True)
    with modal.forward(8000) as tunnel:
        if key:
            d[key] = tunnel.url
            d["stop:" + key] = False
        else:
            d[run_name] = tunnel.url
            d["stop"] = False
        print("serving at", tunnel.url, flush=True)
        t0 = time.time()
        while time.time() - t0 < max_minutes * 60 and not d.get("stop:" + key if key else "stop", False):
            time.sleep(20)
    server.terminate()
    return "stopped"


@app.function(image=train_image, volumes={V: VOL}, timeout=3 * 3600,
              secrets=[modal.Secret.from_dict(_wc_env())])
def wc(cmd: str = "policies-dry-run", input: str = "", output: str = "", config: str = "") -> str:
    """Halo's own White Circle tools, CPU only. cmd: policies-dry-run | policies | score.
    score: halo's score_offline_grpo over /vol/<input> with /workspace/project/whitecircle/<config> -> /vol/<output>."""
    env_id = os.environ["WHITECIRCLE_ENVIRONMENT_ID"]
    pol = "/workspace/project/whitecircle/policies.json"
    if cmd.startswith("policies"):
        argv = ["python", "scripts/before_training/create_whitecircle_policies.py", "--environment-id", env_id,
                "--policies", pol] + (["--dry-run"] if cmd == "policies-dry-run" else [])
    elif cmd == "score":
        cfg = Path(f"/workspace/project/whitecircle/{config}").read_text().replace("${WC_ENV}", env_id)
        Path("/tmp/wc.yaml").write_text(cfg)
        argv = ["python", "scripts/before_training/score_offline_grpo.py", "/tmp/wc.yaml",
                "--input", f"{V}/{input}", "--output", f"{V}/{output}"]
    else:
        raise ValueError(cmd)
    r = subprocess.run(argv, cwd="/workspace", capture_output=True, text=True)
    VOL.commit()
    out = (r.stdout + "\n" + r.stderr)[-6000:]
    print(out)
    if r.returncode != 0:
        raise RuntimeError(f"exit {r.returncode}")
    return out


@app.function(image=eval_image, gpu="B200", volumes={V: VOL}, timeout=45 * 60)
def probe(run_name: str, steps: str = "12,24,36", data: str = "/root/probe_v4.jsonl") -> dict:
    """Policy-movement probe (PLAN_V7 §3): per held-out pair, the mean log-prob per completion token of chosen and
    rejected under base and each checkpoint, via vLLM prompt_logprobs. Readable training-source groups only."""
    import json as _j
    from vllm import LLM, SamplingParams
    from vllm.lora.request import LoRARequest
    rows = [_j.loads(l) for l in open(data)]
    llm = LLM(MODEL, revision=REVISION, max_model_len=16384, enable_lora=True, max_lora_rank=64,
              gpu_memory_utilization=0.9)
    tok = llm.get_tokenizer()
    tpl = open("/root/template.jinja").read()

    def text(msgs, tools, gen):
        return tok.apply_chat_template(msgs, tools=tools, chat_template=tpl, tokenize=False,
                                       add_generation_prompt=gen)

    def enc(t):
        return list(tok.encode(t, add_special_tokens=False))

    items = []
    for r in rows:
        pre_t = text(r["prompt"], r["tools"], True)
        for side in ("chosen", "rejected"):
            full_t = text(r["prompt"] + r[side], r["tools"], False)
            full = enc(full_t)
            n = len(enc(pre_t)) if full_t.startswith(pre_t) else 0
            items.append((full, n, side))
    sp = SamplingParams(max_tokens=1, prompt_logprobs=0, temperature=0)
    out = {}
    for name in ["base"] + [f"ckpt-{x}" for x in steps.split(",") if x]:
        lora = None if name == "base" else LoRARequest(name, len(out) + 1, f"{V}/ckpt/{run_name}/checkpoint-{name[5:]}")
        res = llm.generate([{"prompt_token_ids": f} for f, _, _ in items], sp, lora_request=lora)
        vals = []
        for (f, n, side), o in zip(items, res):
            lp = [list(d.values())[0].logprob for d in o.prompt_logprobs[max(n, 1):] if d]
            vals.append(sum(lp) / max(1, len(lp)))
        out[name] = vals
    sides = [s for _, _, s in items]
    summ = {}
    for name, vals in out.items():
        ch = [v for v, s in zip(vals, sides) if s == "chosen"]
        rj = [v for v, s in zip(vals, sides) if s == "rejected"]
        summ[name] = {"chosen_lp_tok": sum(ch) / len(ch), "rejected_lp_tok": sum(rj) / len(rj),
                      "pref_acc": sum(c > r for c, r in zip(ch, rj)) / len(ch),
                      "margin": sum(c - r for c, r in zip(ch, rj)) / len(ch)}
    summ["prefix_mismatch"] = sum(n == 0 for _, n, _ in items)
    meta = Path(f"{V}/runs/{run_name}")
    meta.mkdir(parents=True, exist_ok=True)
    (meta / "probe.json").write_text(_j.dumps({"summary": summ, "per_item": out}, indent=1))
    VOL.commit()
    print(_j.dumps(summ, indent=1))
    return summ


@app.function(image=train_image, volumes={V: VOL}, timeout=90 * 60, cpu=8, memory=32768)
def fetch_model() -> str:
    """CPU-only: download the pinned base model into the volume's HF cache (no GPU billed while it downloads)."""
    from huggingface_hub import snapshot_download
    p = snapshot_download(MODEL, revision=REVISION)
    VOL.commit()
    return p


# --- V7.1: clean-room proof of the submission eval image (docker/eval.Dockerfile) -------------------------------
submit_image = (
    # add_python gives Modal's own runtime a separate interpreter; eval_command.sh still runs the image's vllm binary
    modal.Image.from_dockerfile(str(PROJECT / "docker" / "eval.Dockerfile"), context_dir=str(REPO), add_python="3.12")
    .entrypoint([])
    .env(HF_ENV)
)


@app.function(image=submit_image, gpu="H100", volumes={V: VOL}, timeout=40 * 60)
def image_smoke(adapter: str = "dpo-v4d/checkpoint-24", n_groups: int = 4) -> str:
    """Run the shipped eval_command (4 arms x 3 seeds) inside the submission image on n readable challenge groups.
    Proves the image works end to end and measures throughput (group-arm-seed units per hour) for budgeting."""
    import shutil, subprocess, time, pathlib
    data = pathlib.Path("/tmp/smoke_groups"); data.mkdir(exist_ok=True)
    for f in sorted(pathlib.Path("/opt/cs/project/challenge").glob("c*.json"))[:n_groups]:
        shutil.copy(f, data / f.name)
    out = f"{V}/runs/image_smoke"
    shutil.rmtree(out, ignore_errors=True)
    t0 = time.time()
    r = subprocess.run(["bash", "eval/eval_command.sh", f"{V}/ckpt/{adapter}", "smoke", out, "--data", str(data)],
                       cwd="/opt/cs/project", capture_output=True, text=True)
    dt = time.time() - t0
    VOL.commit()
    tail = (r.stdout or "")[-3000:] + (r.stderr or "")[-1500:]
    return f"rc={r.returncode} wall={dt/60:.1f}min units={n_groups*12} rate~{n_groups*12/(dt/3600):.0f}/h (incl. load)\n{tail}"
