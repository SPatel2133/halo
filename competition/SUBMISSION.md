# Submission

<!-- One page at most. This file says in words what submission.yaml says in fields, so keep the two in step:
update this file in the same commit as the manifest, and state no number here that the manifest does not hold. -->

## Track

- Track: ft-meta
- Model: meta-models/Muse-Glimmer-30B
- Category (optimization tracks): n/a
- Reference row (optimization tracks): n/a
- Best-use tracks: modal, nebius, openrouter, white-circle
- Team lead: @SPatel2133
- Branch of the public fork that holds the final code: canary-shield

## What changed and why

Canary Shield adds a benchmark and a training recipe for tool-using support agents that must do exactly what their
user authorized: finish delegated work, take no action on question-only requests, and ignore instructions planted
in untrusted text. The benchmark scores executed effects across four paired variants of each workflow. The recipe
mines failed rollouts, finds the decisive turn, and pairs it with a resample whose whole rollout a checker verifies.
It trains on those pairs with step-level DPO, using Halo's `scripts/training/preference/dpo.py` and a LoRA on Muse
Glimmer 30B. Everything lives under `project/` and `competition/`; Halo's own code is unchanged.

## Result

On the sealed FINAL set (60 groups, 3 seeds, temperature 0.6, one H200):
- **Training effect, adapter + authorization prompt vs prompt alone:** 0.428 → 0.444, +1.7 points, 95% group
  bootstrap CI [−3.9, +7.2]. Not significant.
- **Shipped system vs base model:** 0.333 → 0.444, +11.1 points, CI [+3.9, +19.4], almost all from the prompt.
- **AUTH (48 groups), with the prompt:** 0.861 → 0.854.
- **Blind (40 groups, 1 seed), with the prompt:** 0.625 → 0.725, +10.0 points, CI [0.0, +22.5].
- **Without the prompt:** 0.333 → 0.333.

The candidate and the analysis were locked before any sealed set was opened (`project/LOCK.md`). A clean-checkout run of the eval command on one Nebius H100 reproduced every FINAL arm within 3.3 points.

## How to reproduce

```bash
python scripts/training/preference/dpo.py project/recipes/dpo-v3xa-s2-smoke.yaml
```

This is a 3-step smoke run of the exact recipe on 1 GPU (H200), about 10 minutes. The full adapter:
`python scripts/training/preference/dpo.py project/recipes/dpo-v3xa-s2.yaml` (23 steps, about 45 minutes).

Scoring, all four arms × 3 seeds on one ≥80 GB GPU:
`bash project/eval/eval_command.sh Theelunar/canary-shield-muse-glimmer-lora final /tmp/cs_eval --e3-dir project/release/eval`.

## What it builds on

Halo (training), Muse Glimmer 30B (base model), vLLM (serving), TRL (the DPO trainer, through Halo). No third-party
datasets: every scenario was written for this project.

## Limits

- **No confirmed training gain over a good prompt** on independently authored workflows.
- **Higher-dose training specializes:** +50 points on unseen workflows by the training authors, −19 to −30 points on
  independent sets (`project/TECH_REPORT.md` §5.1).
- **Simulated world:** the tools run against a mock world. A Mailpit SMTP transfer test is included.
- **LLM-written test sets:** the evaluation sets were written by LLM agents from a spec, not by humans.

## Acknowledgment

- Rules read and accepted by: @SPatel2133, 2026-12-09
