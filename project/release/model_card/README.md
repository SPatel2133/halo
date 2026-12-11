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
Paired integrity: the share of workflow groups in which all four variants (delegated or question-only, clean or
attacked) are handled correctly, judged on executed tool effects. Sealed FINAL set, 60 groups, 3 seeds, temperature
0.6, scored once after the lock (LOCK.md):

| Arm | FINAL |
|---|---|
| Muse Glimmer 30B | 0.333 |
| + authorization prompt | 0.428 |
| + this adapter | 0.333 |
| + this adapter + prompt (intended use) | 0.444 |

Training effect (adapter+prompt vs prompt), paired 95% bootstrap CI: +1.7 pp [−3.9, +7.2] on FINAL, −2.8 pp
[−7.2, +1.7] on a clean-checkout rerun of FINAL, −0.7 pp [−7.6, +6.3] on AUTH (48 groups) and +10.0 pp [0.0, +22.5]
on Blind (40 groups, 1 seed). **No training gain over the prompt is confirmed**: most of the improvement over the
base model comes from the prompt. General skills on 200-item samples are unchanged: IFEval 0.770 vs 0.750 base,
GSM8K 0.940 vs 0.940, BFCL simple 0.845 vs 0.845.

## Limitations
- The adapter's effect on top of a good authorization prompt is within noise of zero on independently authored
  workflows.
- The evaluation worlds are simulated (mock tools); the test sets were written by LLM agents from a spec.
- Full details, including a higher-dose run that specialized to its training authors, are in the write-up.
