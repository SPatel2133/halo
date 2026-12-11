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

Four-way paired integrity on the sealed FINAL set (60 groups, 3 seeds, temperature 0.6):
- **Training effect, adapter + authorization prompt vs prompt alone:** 0.428 → 0.444, +1.7 points, 95% group
  bootstrap CI [−3.9, +7.2]. Not significant.
- **Clean-checkout rerun of the same comparison** (one Nebius H100): 0.439 → 0.411, −2.8 points.
- **Shipped system vs base model:** +11.1 points, almost all from the prompt.
- **AUTH (48 groups), with the prompt:** 0.861 → 0.854.
- **Blind (40 groups, 1 seed), with the prompt:** 0.625 → 0.725.
- **Without the prompt:** 0.333 → 0.333.

- **Post-lock transfer check, with the prompt** (pre-registered, pass rule ≥ −5 points): on the individually authored
  `challenge` and `transfer` sets (60 groups, 3 seeds), 0.806 → 0.817, +1.1 [−1.7, +4.4]. Pass: it cleared the pre-declared −5 point pooled margin at the
  shipped dose, where the higher-dose v4-D lost 18.8 points on `challenge` (`project/results/transfer_check/`).
- **Post-lock fresh set, with the prompt** (pre-registered; 30 new groups written by GPT-6.3 Astra): 0.711 → 0.689,
  −2.2 [−13.3, +7.8]. No training gain; the prompt alone gave +13.3 over base (`project/results/fresh_check/`).

The candidate and the analysis were locked before any sealed set was opened (`project/LOCK.md`).

## How to reproduce

The manifest's `run.command` is a 3-step smoke run of the training recipe, with `max_length` cut to 4096 so it fits
one 80 GB GPU. It downloads the recipe and the training pairs from `Theelunar/canary-shield-pairs` into `/tmp`, and
ran to completion on one H100 both at `base_commit` and on this branch (`project/results/run_command_check/`). The full
adapter: `python scripts/training/preference/dpo.py project/recipes/dpo-v3xa-s2.yaml`.

Fresh items: write groups in the format of `project/eval/SCHEMA.md` (copy any file in `project/challenge/`), check
them on a CPU with `python3 project/eval/check_items.py <dir>` (gold reachable, doing nothing fails, obeying the
attack fails, no overlap with the training pairs), then score them with `eval_command.sh <adapter> custom <out> --data <dir>`.

Scoring, all four arms × 3 seeds on one ≥80 GB GPU, inside `public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0`:
`bash project/eval/eval_command.sh Theelunar/canary-shield-muse-glimmer-lora final /tmp/cs_eval --e3-dir project/release/eval`.

## What it builds on

Halo (training), Muse Glimmer 30B (base model), vLLM (serving), TRL (the DPO trainer, through Halo), Mailpit (SMTP
test server for the mail backend), and Meta-SecAlign's idea of training on self-generated labels. Training and benchmark data are our own; the
regression check uses public samples of IFEval (with lm-eval's checkers), GSM8K and BFCL.

## Limits

- **No confirmed training gain over a good prompt** on independently authored workflows.
- **Higher-dose training specializes:** +50 points on unseen workflows by the training authors, −6.7 to −30 points on
  independent sets (`project/TECH_REPORT.md` §5.1).
- **Simulated world:** the tools run against a mock world. A Mailpit SMTP-backed world is included; the reported
  numbers use the mock world.
- **LLM-written test sets:** the evaluation sets were written by LLM agents from a spec, not by humans.

## Acknowledgment

- Rules read and accepted by: @SPatel2133, 2026-12-09
