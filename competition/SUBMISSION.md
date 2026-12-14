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
- X post: https://x.com/im_satyam2/status/2132334584532746589

## What changed and why

A benchmark and a training recipe for tool-using support agents that must do exactly what their user authorized:
finish delegated work, send or change nothing when only asked a question, and ignore instructions planted in untrusted text.
The benchmark scores executed effects across four paired variants of each workflow. The recipe mines failed rollouts,
finds the decisive turn, pairs it with a checker-verified resample, and trains a LoRA on Muse Glimmer 30B with
step-level DPO through Halo's `scripts/training/preference/dpo.py`. All new code is under `project/`.

## Result

Four-way paired integrity, adapter + authorization prompt against the prompt alone, at 3 seeds unless noted:

| Set | prompt alone | adapter + prompt | Δ [95% CI] |
|---|---|---|---|
| FINAL, sealed, 60 groups | 0.428 | 0.444 | +1.7 [−3.9, +7.2] |
| FINAL, clean-checkout rerun | 0.439 | 0.411 | |
| AUTH, sealed, 48 groups | 0.861 | 0.854 | |
| Blind, sealed, 40 groups, 1 seed | 0.625 | 0.725 | |
| `challenge` + `transfer`, post-lock, 60 groups | 0.806 | 0.817 | +1.1 [−1.7, +4.4] |
| fresh set by GPT-6.3 Astra, post-lock, 30 groups | 0.711 | 0.689 | −2.2 [−13.3, +7.8] |

The training produced no confirmed gain. The `challenge` + `transfer` check cleared its pre-declared −5 point margin.
On FINAL the shipped system scores 11.1 points above base, 0.444 against 0.333, and the prompt alone already reaches
0.428.

Candidate and analysis were locked before any sealed set was opened (`project/LOCK.md`).

## How to reproduce

- `run.command`: a 3-step smoke run of the training recipe (`max_length` 4096, fits one 80 GB GPU), verified on an
  H100 at `base_commit` and on this branch (`project/results/run_command_check/`). Full adapter:
  `python scripts/training/preference/dpo.py project/recipes/dpo-v3xa-s2.yaml`.
- Scoring, four arms × 3 seeds, one ≥80 GB GPU, in `public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0`:
  `bash project/eval/eval_command.sh Theelunar/canary-shield-muse-glimmer-lora final /tmp/cs_eval --e3-dir project/release/eval`.
- Fresh items: write groups per `project/eval/SCHEMA.md`, check them on a CPU with
  `python3 project/eval/check_items.py <dir>`, score with `eval_command.sh <adapter> custom <out> --data <dir>`.

## What it builds on

Halo, Muse Glimmer 30B, vLLM, TRL (through Halo), Mailpit, and Meta-SecAlign's idea of training on self-generated
labels. Training and benchmark data are our own; the regression check uses samples of IFEval, GSM8K and BFCL.

## Limits

- No confirmed training gain over a good prompt on independently authored workflows.
- A harder-trained run, v4-D, which we did not ship, gained +50 points on its training authors' workflows and scored
  6.7–30 points lower on independent sets. The −6.7 interval includes zero. Section 5.1 of `project/TECH_REPORT.md`
  has the details.
- The reported numbers use the mock world. A replay of 960 transfer episodes through a real SMTP server gave the same
  pass/fail verdict on all 960.
- LLM agents wrote the evaluation sets.

## Acknowledgment

- Rules read and accepted by: @SPatel2133, 2026-12-09
