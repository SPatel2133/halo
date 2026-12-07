"""Serve base Muse Glimmer (or base + a LoRA adapter from the bucket) with vLLM on one HF Jobs H200.

Same image, flags and chat template as modal_app.serve (vllm/vllm-openai:v0.32.0), so results stay comparable.
The port is exposed through the HF Jobs proxy, which requires an HF token with read access to this namespace:
clients send the HF token as their bearer key (VLLM_KEY), so vLLM itself runs without --api-key.

  uv run --no-project --with "huggingface_hub>=1.8" python project/hf_serve.py start --run-name base|sft-v2
  uv run --no-project --with "huggingface_hub>=1.8" python project/hf_serve.py stop --job-id <id>

`start` waits until /v1/models answers and writes the base URL to results/hf_serve_<run>.url (no secrets in it).
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from huggingface_hub import HfApi, Volume, cancel_job, inspect_job, run_job

REPO = Path(__file__).resolve().parent.parent
PROJECT = REPO / "project"
IMAGE = "vllm/vllm-openai:v0.32.0"
MODEL = "meta-models/Muse-Glimmer-30B"
REVISION = "1297fd7dfeac4598948a5d15886968435c81c2b7"
TEMPLATE = "jinja-templates/muse-glimmer/muse-glimmer-reasoning-effort.jinja"
BUCKET = "canary-shield-runs"
MNT = "/outputs"


def _token() -> str:
    for line in open(REPO / ".env"):
        if line.startswith("HF_TOKEN="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("HF_TOKEN missing from .env")


def start(run: str, timeout: str, adapter: str | None, base_dir: str | None = None) -> None:
    tok = _token()
    user = HfApi(token=tok).whoami()["name"]
    bucket = f"{user}/{BUCKET}"
    subprocess.run(["hf", "buckets", "cp", str(REPO / TEMPLATE), f"hf://buckets/{bucket}/serve/template.jinja"],
                   check=True, env={**__import__("os").environ, "HF_TOKEN": tok}, stdout=subprocess.DEVNULL)
    # A GRPO round trains its LoRA over a merged SFT model: serve that merged base (bucket merged/<run>) instead.
    model = ["vllm", "serve", f"{MNT}/merged/{base_dir}"] if base_dir else ["vllm", "serve", MODEL, "--revision", REVISION]
    cmd = model + ["--served-model-name", "base",
           "--max-model-len", "16384", "--gpu-memory-utilization", "0.90",
           "--enable-auto-tool-choice", "--tool-call-parser", "muse_glimmer",
           "--reasoning-parser", "muse_glimmer", "--chat-template", f"{MNT}/serve/template.jinja",
           "--host", "0.0.0.0", "--port", "8000"]
    if run != "base":
        # Halo leaves the adapter in checkpoint-<step> dirs only: serve the newest one (or the root, if it holds one).
        d = f"{MNT}/ckpt/{adapter or run}"
        resolve = (f'A={d}; [ -f $A/adapter_config.json ] || A=$(ls -d {d}/checkpoint-* | sort -t- -k2 -n | tail -1); '
                   'echo "serving adapter $A"; ')
        cmd = ["bash", "-lc", resolve + "exec " + " ".join(cmd) +
               ' --enable-lora --max-lora-rank 64 --lora-modules "cs=$A"']
    job = run_job(image=IMAGE, command=cmd, flavor="h200", timeout=timeout, name=f"canary-shield-serve-{run}",
                  env={"HF_HOME": "/tmp/hf", "HF_HUB_DISABLE_TELEMETRY": "1"}, secrets={"HF_TOKEN": tok},
                  volumes=[Volume(type="bucket", source=bucket, mount_path=MNT, read_only=True)],
                  expose=[8000], token=tok)
    url = f"https://{job.id}--8000.hf.jobs"
    print("job", job.id, job.url, flush=True)
    for _ in range(180):
        st = inspect_job(job_id=job.id, token=tok).status.stage
        if st in ("ERROR", "CANCELED", "COMPLETED", "DELETED"):
            sys.exit(f"job ended early: {st}")
        try:
            req = urllib.request.Request(f"{url}/v1/models", headers={"Authorization": f"Bearer {tok}"})
            urllib.request.urlopen(req, timeout=10)
            break
        except Exception:
            time.sleep(10)
    else:
        sys.exit("vLLM did not come up in 30 min")
    (PROJECT / f"results/hf_serve_{run}.url").write_text(url + "\n")
    (PROJECT / f"results/hf_serve_{run}.job").write_text(job.id + "\n")
    print("serving at", url)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["start", "stop"])
    p.add_argument("--run-name", default="base")
    p.add_argument("--adapter", default=None, help="ckpt subdir in the bucket (default: run name)")
    p.add_argument("--timeout", default="3h")
    p.add_argument("--base-dir", default=None, help="serve bucket merged/<name> as the base (GRPO rounds)")
    p.add_argument("--job-id", default=None)
    a = p.parse_args()
    if a.action == "start":
        start(a.run_name, a.timeout, a.adapter, a.base_dir)
    else:
        job = a.job_id or (PROJECT / f"results/hf_serve_{a.run_name}.job").read_text().strip()
        cancel_job(job_id=job, token=_token())
        (PROJECT / f"results/hf_serve_{a.run_name}.url").unlink(missing_ok=True)
        print("canceled", job)


if __name__ == "__main__":
    main()
