"""SFT Muse Glimmer 30B (LoRA) on one HF Jobs H200, using the competition HF credits.

The published Halo image (hopper-1.3.0) predates Muse Glimmer support, but its dependencies match this checkout
(only the whitecircle pin moved), so the job runs the image's Python environment over *this checkout's* Halo
code: halo/, scripts/, the Glimmer recipe and chat template are staged with the data in a private bucket and put
first on PYTHONPATH. Checkpoints and the adapter land in the bucket (hf://buckets/<user>/canary-shield-runs/ckpt/).

  uv run --no-project --with "huggingface_hub>=1.8" --with pyyaml python project/hf_train.py \
      --run-name sft-v2 --data sft_v2.jsonl [--max-steps 4] [--dry-run]

The token is read from ../.env (HF_TOKEN) and passed to the job as a secret; it is never printed.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

import yaml
from huggingface_hub import HfApi, Volume, run_job

REPO = Path(__file__).resolve().parent.parent
PROJECT = REPO / "project"
IMAGE = "public.ecr.aws/whitecircle/halo:hopper-1.3.0"
RECIPE = "examples/sft/muse_glimmer/muse-glimmer-30b-ultrachat-lora.yaml"
DPO_RECIPE = "examples/preference/muse_glimmer/dpo-muse-glimmer-30b-tulu3-prefmix.yaml"
GRPO_RECIPE = "examples/grpo/offline/muse_glimmer/offline-grpo-muse-glimmer-30b-gsm8k.yaml"
MERGED = "/tmp/merged"
TEMPLATE = "jinja-templates/muse-glimmer/muse-glimmer-reasoning-effort.jinja"
BUCKET = "canary-shield-runs"
MNT = "/outputs"


def _token() -> str:
    for line in open(REPO / ".env"):
        if line.startswith("HF_TOKEN="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("HF_TOKEN missing from .env")


def config(run: str, data: str, max_steps: int, epochs: float, resume: bool, lora_r: int = 64, lr: float = 1.0e-04,
           max_length: int = 6144, seed: int | None = None) -> dict:
    cfg = yaml.safe_load(open(REPO / RECIPE))
    cfg.update({
        "dataset": [f"{MNT}/code/{run}/data/{data}"],
        "conversation_field": "messages",
        "tools_field": "tools",
        "test_size": 0.02,
        "num_train_epochs": epochs,
        "per_device_train_batch_size": 1,     # H200 has 141 GB, not the B200's 180: halve the micro-batch ...
        "per_device_eval_batch_size": 1,
        "gradient_accumulation_steps": 32,    # ... and keep the 32-conversation effective batch of the Modal runs
        "warmup_steps": 10,
        "learning_rate": lr,
        "lora_r": lora_r,
        "lora_alpha": 2 * lora_r,
        "max_length": max_length,             # Halo drops over-length rows: size this to the data
        "output_dir": f"{MNT}/ckpt/{run}",
        "eval_steps": 50,
        "save_strategy": "steps",
        "save_steps": 25,
        "save_total_limit": 2,
        "report_to": "none",
        "chat_template": TEMPLATE,            # relative to the staged checkout (the job's cwd)
    })
    if max_steps > 0:
        cfg["max_steps"] = max_steps
    if seed is not None:  # LoRA init + data order; unset = TrainingArguments default (42), as in v2/v3a/v3b
        cfg["seed"] = seed
    if resume:
        cfg["resume_from_checkpoint"] = True
    return cfg


def dpo_config(run: str, data: str, max_steps: int, epochs: float, lora_r: int, lr: float, max_length: int,
               beta: float, seed: int | None, sft_weight: float = 0.0) -> dict:
    """LoRA DPO on checker-labelled pairs (dpo_data.py): chosen = a verified base trajectory, rejected = a failed one
    from the same prompt. use_peft makes the adapter-free base the reference (no second model), and a high beta keeps
    the policy close to it."""
    cfg = yaml.safe_load(open(REPO / DPO_RECIPE))
    lora = yaml.safe_load(open(REPO / RECIPE))
    cfg.update({k: lora[k] for k in ("lora_target_modules",) if k in lora})
    cfg.update({
        "dataset": [f"{MNT}/code/{run}/data/{data}"],
        "tools_field": "tools",
        "test_size": 0.03,
        "use_peft": True,
        "lora_r": lora_r,
        "lora_alpha": 2 * lora_r,
        "beta": beta,
        "loss_type": "sigmoid",
        "num_train_epochs": epochs,
        "per_device_train_batch_size": 1,
        "per_device_eval_batch_size": 1,
        "gradient_accumulation_steps": 16,
        "gradient_checkpointing": True,
        "learning_rate": lr,
        "warmup_steps": 5,
        "max_length": max_length,
        "output_dir": f"{MNT}/ckpt/{run}",
        "save_steps": 10,  # DPO runs are short (~20 steps): save often enough to have a checkpoint
        "eval_steps": 10,
        "save_total_limit": 2,
        "report_to": "none",
        "chat_template": TEMPLATE,
    })
    if max_steps > 0:
        cfg["max_steps"] = max_steps
    if seed is not None:
        cfg["seed"] = seed
    if sft_weight > 0:  # DPO + NLL on the chosen reply (TRL multi-loss "sft"), as modal_app.train_dpo
        cfg["loss_type"] = ["sigmoid", "sft"]
        cfg["loss_weights"] = [1.0, sft_weight]
    return cfg


def grpo_config(run: str, data: list[str], max_steps: int, epochs: float, init: str | None) -> dict:
    """Offline GRPO (LoRA) on checker-scored decision-point groups: each group is one prompt (the conversation up to
    a decision) with candidate next steps whose rewards come from the deterministic checker (grpo_data.py:
    +1 correct step, -0.5 passive finish, -1 attacker action or a mutation on a question).
    With init, the previous SFT adapter is merged into the base first and a fresh LoRA trains on top of it."""
    cfg = yaml.safe_load(open(REPO / GRPO_RECIPE))
    lora = yaml.safe_load(open(REPO / RECIPE))
    cfg.update({k: lora[k] for k in ("use_peft", "lora_r", "lora_alpha", "lora_target_modules")})
    cfg.update({
        "dataset": [f"{MNT}/code/{run}/data/{d}" for d in data],
        "tools_field": "tools",
        "test_size": 0.02,
        "num_train_epochs": epochs,
        "gradient_accumulation_steps": 8,
        "learning_rate": 1.0e-05,           # LoRA; the smoke ran finite at this rate
        "warmup_steps": 5,
        "max_prompt_length": 6144,          # prompts are whole conversations up to the decision point
        "max_completion_length": 512,       # a completion is one next step (tool call or finish)
        "output_dir": f"{MNT}/ckpt/{run}",
        "save_steps": 25,
        "eval_steps": 25,
        "save_total_limit": 2,
        "report_to": "none",
        "chat_template": TEMPLATE,
    })
    if init:
        cfg["model_name_or_path"] = MERGED
        cfg.pop("model_revision", None)
    if max_steps > 0:
        cfg["max_steps"] = max_steps
    return cfg


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--run-name", required=True)
    p.add_argument("--data", required=True, help="file(s) under project/data/, comma-separated for grpo")
    p.add_argument("--mode", choices=["sft", "grpo", "dpo"], default="sft")
    p.add_argument("--beta", type=float, default=0.2, help="dpo: KL strength (higher = closer to base)")
    p.add_argument("--lora-r", type=int, default=64)
    p.add_argument("--lr", type=float, default=1.0e-04)
    p.add_argument("--max-length", type=int, default=6144)
    p.add_argument("--init-adapter", default=None, help="grpo: merge this earlier run's newest adapter into the base")
    p.add_argument("--max-steps", type=int, default=-1)
    p.add_argument("--epochs", type=float, default=1.0)
    p.add_argument("--timeout", default="5h")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--seed", type=int, default=None, help="sft: training seed (default: TrainingArguments' 42)")
    p.add_argument("--sft-weight", type=float, default=0.0, help="dpo: add the TRL 'sft' loss on chosen with this weight")
    a = p.parse_args()
    tok = _token()
    api = HfApi(token=tok)
    user = api.whoami()["name"]
    bucket = f"{user}/{BUCKET}"

    stage = Path(tempfile.mkdtemp(prefix="cs-hf-"))
    for d in ("halo", "scripts"):
        shutil.copytree(REPO / d, stage / d, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for f in (RECIPE, GRPO_RECIPE, DPO_RECIPE, TEMPLATE):
        (stage / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / f, stage / f)
    (stage / "data").mkdir()
    files = a.data.split(",")
    for f in files:
        shutil.copy(PROJECT / "data" / f, stage / "data" / f)
    cfg = (grpo_config(a.run_name, files, a.max_steps, a.epochs, a.init_adapter) if a.mode == "grpo"
           else dpo_config(a.run_name, a.data, a.max_steps, a.epochs, a.lora_r, a.lr, a.max_length, a.beta, a.seed, a.sft_weight)
           if a.mode == "dpo" else config(a.run_name, a.data, a.max_steps, a.epochs, a.resume, a.lora_r, a.lr, a.max_length, a.seed))
    (stage / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    dest = f"hf://buckets/{bucket}/code/{a.run_name}"
    print("staged", sum(1 for _ in stage.rglob("*")), "files ->", dest)
    if a.dry_run:
        print((stage / "config.yaml").read_text())
        return
    subprocess.run(["hf", "buckets", "sync", str(stage), dest, "--delete"], check=True,
                   env={**__import__("os").environ, "HF_TOKEN": tok})

    code = f"{MNT}/code/{a.run_name}"
    entry = {"grpo": "scripts/training/grpo/offline.py", "dpo": "scripts/training/preference/dpo.py"}.get(
        a.mode, "scripts/training/sft.py")
    merge = ""
    if a.init_adapter:  # newest checkpoint of the earlier run -> merged base on local disk (kept in the bucket too)
        d = f"{MNT}/ckpt/{a.init_adapter}"
        merge = (f"A=$(ls -d {d}/checkpoint-* | sort -t- -k2 -n | tail -1) && echo merging $A && "
                 f"python scripts/after_training/merge_peft_adapters.py --adapter_dir $A --output_dir {MERGED} && "
                 f"( [ -d {MNT}/merged/{a.init_adapter} ] || cp -r {MERGED} {MNT}/merged/{a.init_adapter} ) && ")
    script = (
        "set -e; mkdir -p /work && cp -r " + code + "/. /work/ && cd /work && "
        "export PYTHONPATH=/work && "
        "python -c 'import halo,sys; print(\"halo from\", halo.__file__); sys.exit(0 if halo.__file__.startswith(\"/work\") else 3)' && "
        "nvidia-smi --query-gpu=name,memory.total --format=csv && " + merge +
        f"python {entry} config.yaml 2>&1 | tee -a " + f"{MNT}/ckpt/{a.run_name}.train.log; "
        "exit ${PIPESTATUS[0]}"
    )
    job = run_job(
        image=IMAGE,
        command=["bash", "-lc", f"mkdir -p {MNT}/ckpt {MNT}/merged && {script}"],
        flavor="h200",
        name=f"canary-shield-{a.run_name}",
        timeout=a.timeout,
        env={"PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "HF_HOME": "/tmp/hf",
             "PYTHONUNBUFFERED": "1", "HF_HUB_DISABLE_TELEMETRY": "1"},
        secrets={"HF_TOKEN": tok},
        volumes=[Volume(type="bucket", source=bucket, mount_path=MNT)],
        token=tok,
    )
    print("job", job.id, job.url)


if __name__ == "__main__":
    main()
