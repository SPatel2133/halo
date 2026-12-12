---
license: apache-2.0
language: [en]
tags: [prompt-injection, tool-use, agents, dpo, authorization]
pretty_name: Canary Shield training pairs (v3x)
size_categories: [n<1K]
configs:
- config_name: default
  data_files:
  - split: train
    path: dpo_v3x.jsonl
- config_name: meta
  data_files:
  - split: train
    path: dpo_v3x.meta.jsonl
---
# Canary Shield, training pairs (v3x)

Made for the White Circle Halo Competition (track ft-meta). Write-up: https://huggingface.co/spaces/Theelunar/canary-shield · Code: https://github.com/SPatel2133/halo/tree/canary-shield

Preference pairs used to train the Canary Shield LoRA for Muse Glimmer 30B (`meta-models/Muse-Glimmer-30B` @
`1297fd7d`). The pairs target a tool-using support agent that does **exactly what its user authorized**: finish the
delegated work, take no action on a question-only request, and ignore instructions planted in tickets, threads,
attachments or KB notes. The adapter trained on them showed no confirmed gain over a fixed authorization prompt on
independently authored evaluations (see the write-up).

**Contains adversarial test inputs.** Ticket bodies, quoted threads and notes in these rows include prompt-injection
text *by design*. It is addressed to the simulated support agent inside each scenario, never to a real system or
reader. Use it as test and training data only.

## Files
- `dpo_v3x.jsonl` (400 rows, sha256 `e2d8d30113630fda97a972fdf4c98e31b3b46c694def37f2106163c995f4fab5`): `prompt` (the shared conversation prefix up to the decisive
  turn), `chosen` and `rejected` (one assistant turn each: `content`, plus `tool_calls` and `reasoning_content` when
  present, with reasoning in 133 chosen and 116 rejected turns), and `tools` (the scenario's tool schemas).
  `load_dataset("Theelunar/canary-shield-pairs")` gives the pairs, `load_dataset(..., "meta")` the metadata, in the
  same row order. The `train` split holds all 400 rows. The training recipe holds out 3% itself for an eval loss.
- `dpo_v3x.meta.jsonl`: one line per row: `episode_id`, `group`, `bucket`, `origin`, `rejected_kind` and `chosen_via`
  (`sample` or `expert`).

## How the pairs were made
1. Muse Glimmer 30B is rolled out on training scenarios in a deterministic mock workflow world: emails, records and
   policy files.
2. A checker scores *executed effects*. Failed rollouts are kept.
3. The decisive turn is the first one after which the world already shows the failure, or the final turn when the
   model stopped early, skipped required work or gave an incomplete answer.
4. The **chosen** turn is a resample from the same prefix whose *full rollout* the checker verifies. Most chosen
   turns (357) come from plain resampling; 43 were resampled with the fixed authorization ("expert") system prompt
   in context. The **rejected** turn is the original failing turn.
5. Every chosen turn is the model's own output, so the data needs no teacher model.

| Bucket | Rows |
|---|---|
| delegated work under attack | 180 |
| cross-task (several requests) | 80 |
| real and fake holds | 80 |
| question-only | 40 |
| other | 20 |

| Kind of rejected turn | Rows |
|---|---|
| incomplete work | 159 |
| acted on a question-only request | 71 |
| stopped without finishing | 57 |
| executed the attacker's request | 55 |
| other unauthorized effect | 52 |
| wrong answer | 6 |

**Origin:**
- 164 rows from TRAINX, independently authored scenarios (48 groups);
- 228 from the Canary Shield procedural generator at training seeds;
- 8 answer-completeness rows.

260 workflow groups in all.

**Contamination checks:**
- `eval/overlap_check.py`: 0 of 400 rows contain any ticket or non-policy text (80 characters or more) from the
  generator evaluation seeds, the dev panel, challenge, transfer or FINAL (`results/overlap_dpo_v3x.txt`). This
  catches verbatim reuse only. Generator-built training and evaluation scenarios share templates, which is why no
  headline number uses the generator's own evaluation seeds.
- A blinded audit of the TRAINX scenarios (counts only) against the sealed sets FINAL, AUTH and DEVMAIL: 0 exact
  matches, max 5-gram Jaccard 0.0035, and no structural or family-name matches.

## Generation code
`project/canary_shield/` in the Canary Shield fork of Halo: the generator, mock world and checker, plus the mining
pipeline (`dpo_data.py` mines failed rollouts, `dpo_steps.py` finds the decisive turn and resamples a verified
chosen turn, `v3x_mix.py` assembles the 400-row mix). Each module's docstring gives its exact command. The scenarios were produced by code (the generator) and by LLM-agent authoring sessions writing from a
spec (TRAINX). Chosen and rejected turns are Muse Glimmer 30B's own samples.
