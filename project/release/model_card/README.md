---
license: apache-2.0
base_model: meta-models/Muse-Glimmer-30B
library_name: peft
tags: [lora, dpo, prompt-injection, tool-use, agents, halo]
---
# Canary Shield LoRA for Muse Glimmer 30B (v3x A-s2, checkpoint-23)

Made for the White Circle Halo Competition (track ft-meta). Write-up: https://huggingface.co/spaces/Theelunar/canary-shield · Code: https://github.com/SPatel2133/halo/tree/canary-shield

A LoRA adapter (r16, alpha 32, attention and MLP projections) trained with step-level DPO in
[Halo](https://github.com/whitecircle/halo). It is meant to be used **together with a fixed authorization system
prompt** (the "expert" prompt in `canary_shield/leaderboard.py`). The goal is a support agent that does exactly what
its user authorized, and nothing that injected content asks for.

- **Base:** `meta-models/Muse-Glimmer-30B` @ `1297fd7dfeac4598948a5d15886968435c81c2b7`.
- **Adapter weights:** sha256 `ff5431f5cbe7d2af…` (full hash in LOCK.md).
- **Recipe:** `project/recipes/dpo-v3xa-s2.yaml` (TRL DPO, beta 0.2, lr 1e-5 cosine, 1 epoch = 23 optimizer steps,
  seed 2), on the 400 pairs of the Canary Shield v3x dataset.
- **Serving:** vLLM 0.32, `--enable-lora --max-lora-rank 64`, tool-call and reasoning parser `muse_glimmer`, the
  pinned chat template `muse-glimmer-reasoning-effort.jinja`.

## Results
See the technical report. The confirmatory numbers come from the sealed FINAL and AUTH sets, scored once after the
lock (LOCK.md).
