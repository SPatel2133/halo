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
TEMPLATE = "jinja-templates/muse-glimmer/muse-glimmer-reasoning-effort.jinja"
BUCKET = "canary-shield-runs"
MNT = "/outputs"


def _token() -> str:
    for line in open(REPO / ".env"):
        if line.startswith("HF_TOKEN="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("HF_TOKEN missing from .env")


def config(run: str, data: str, max_steps: int, epochs: float, resume: bool) -> dict:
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
        "learning_rate": 1.0e-04,
        "max_length": 6144,                   # teacher rows reach ~5k tokens; Halo drops over-length rows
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
    if resume:
        cfg["resume_from_checkpoint"] = True
    return cfg


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--run-name", required=True)
    p.add_argument("--data", required=True, help="file under project/data/")
    p.add_argument("--max-steps", type=int, default=-1)
    p.add_argument("--epochs", type=float, default=1.0)
    p.add_argument("--timeout", default="5h")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    tok = _token()
    api = HfApi(token=tok)
    user = api.whoami()["name"]
    bucket = f"{user}/{BUCKET}"

    stage = Path(tempfile.mkdtemp(prefix="cs-hf-"))
    for d in ("halo", "scripts"):
        shutil.copytree(REPO / d, stage / d, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for f in (RECIPE, TEMPLATE):
        (stage / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / f, stage / f)
    (stage / "data").mkdir()
    shutil.copy(PROJECT / "data" / a.data, stage / "data" / a.data)
    (stage / "config.yaml").write_text(yaml.safe_dump(config(a.run_name, a.data, a.max_steps, a.epochs, a.resume),
                                                      sort_keys=False))
    dest = f"hf://buckets/{bucket}/code/{a.run_name}"
    print("staged", sum(1 for _ in stage.rglob("*")), "files ->", dest)
    if a.dry_run:
        print((stage / "config.yaml").read_text())
        return
    subprocess.run(["hf", "buckets", "sync", str(stage), dest, "--delete"], check=True,
                   env={**__import__("os").environ, "HF_TOKEN": tok})

    code = f"{MNT}/code/{a.run_name}"
    script = (
        "set -e; mkdir -p /work && cp -r " + code + "/. /work/ && cd /work && "
        "export PYTHONPATH=/work && "
        "python -c 'import halo,sys; print(\"halo from\", halo.__file__); sys.exit(0 if halo.__file__.startswith(\"/work\") else 3)' && "
        "nvidia-smi --query-gpu=name,memory.total --format=csv && "
        "python scripts/training/sft.py config.yaml 2>&1 | tee -a " + f"{MNT}/ckpt/{a.run_name}.train.log; "
        "exit ${PIPESTATUS[0]}"
    )
    job = run_job(
        image=IMAGE,
        command=["bash", "-lc", f"mkdir -p {MNT}/ckpt && {script}"],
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
