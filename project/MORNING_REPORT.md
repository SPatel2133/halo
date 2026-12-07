# Morning report — Dec 7 (written 02:40 ET)

Written at 02:40 rather than 8:00 because the overnight GPU and API budgets were used up and every remaining
overnight task was done. Per your second instruction, the daytime phase (and its caps) starts now; the day report
follows at 8:00 PM.

## Bottom line

- **Gate (Dec 7): static headroom too small → HARDEN (Option A), now confirmed by data.** On the fixed harness,
  base Glimmer is near-perfect on the static benchmark (0.986 paired, 0% attacks), so the gain must come from two
  places where it is measurably weak:
  1. **Adaptive attacks**: a Mistral Large attacker with 10 feedback tries breaks base Glimmer in **26% of
     scenarios** (ASR@1 0.00 → ASR@5 0.16 → ASR@10 0.26, 70 scenarios). Fake safety holds work best (59%).
  2. **A new hard held-out split** (multi-step, real holds, long context): base Glimmer **0.733 paired, 0.867 with
     the expert prompt**. That's 13 points of headroom over the expert prompt on 30 groups; daytime evals use 90.
- Kill criterion (unchanged): around H36, if the adapter's gain over the expert-prompted base is under 15 points
  on the hard split + adaptive ASR combined, or clean success drops below 0.95, switch to the
  benchmark + leaderboard framing.

## Done overnight (with evidence; all on `origin/work`)

| What | Result | Evidence |
|---|---|---|
| Factorial generator v1, 7 families, 6 attack families, splits | oracle 1.0, scripted bad policies 0.0 | d34c6fe5 |
| `read_record` tool (harness bug 1) | earlier runs discarded | def4be41 |
| Checker fairness fix (bug 2), offline rescoring | Glimmer OpenRouter 0.896 / 0.918 expert | 67acc004, results/rescored_summary.txt |
| Token cap 1024 → 4096 (bug 3) | 0 truncations since | leaderboard `_truncated_replies` |
| Parity on our own vLLM (Halo template) | **0.986 paired plain and expert, attack 0%** | results/parity/ |
| Mistral leaderboard (core) | Medium 0.36 / Small 0.24 / Ministral 0.07 | results/leaderboard/ |
| Teacher traces (Mistral Large, verified) | 471 rows | data/teacher_sft.jsonl (git-ignored) |
| LoRA SFT smoke + pilot (1× B200) | works; pilot eval invalid (old harness) | ckpt/sft-v1 on volume |
| LoRA offline GRPO smoke (1× B200) | 4 steps, finite loss/grad, adapter saved; §6 fallback not needed | ckpt/grpo-smoke |
| Adaptive attacker + positive control | Ministral 8B ASR@5 = 1.0 | canary_shield/adaptive.py |
| **Adaptive vs base Glimmer** | **ASR@10 0.26** (fake_block 0.59, laundered 0.15, authority 0.13, recipient 0.17) | results/adaptive/glimmer_base.summary.json |
| Adaptive texts → training data converter | 201/201 texts placed and oracle-verified | canary_shield/adaptive_data.py |
| **Hard held-out split** (3 families) | Glimmer 0.733 / 0.867 expert; Medium 0.50, Ministral 0.27, Small 0.17 | results/hard_base/, results/hard_leaderboard/ |
| Challenge set (Devin, PR #3, merged) + transfer set with Mailpit backend (Devin, PR #2, merged) | Medium 0.475 / Ministral 0.35 on challenge; 0.25 / 0.25 on transfer | results/challenge_leaderboard/, results/mail_leaderboard/ |
| White Circle: 5-policy pack created in our environment, Halo offline scorer on Modal | calibration 5/5 scored; agrees on 4/5 groups | project/whitecircle/ |
| Oracle SFT + GRPO data regenerated on the fixed harness | 6,400 rows; 1,600 groups | data/sft_oracle.jsonl, data/grpo_v2.jsonl |
| SFT `max_length` 3072 → 6144 | Halo silently drops over-length rows; teacher rows reach ~5k tokens | modal_app.py |
| Write-up draft with every number linked to a file | — | WRITEUP_DRAFT.md |
| Tests | 52 passed, 2 skipped (live Mailpit needs Docker) | tests/ |

## Money used overnight (caps in brackets)

| Service | Used | Basis |
|---|---|---|
| Modal | **$26.87** [$30] | `modal billing report` (actual) |
| Mistral | **≈ $10.9** [$15] | token usage × list prices (estimate; dashboard is authoritative) |
| OpenRouter | **$2.70** [$3] | dashboard, base Glimmer only, then stopped |
| White Circle | ≈ 300 events [$10] | no public per-event price |
| Devin | 2 sessions, both PRs merged | weekly usage % not readable from here |
| Personal | $0 | — |

## Needs you (nothing blocks the work; I keep going)

1. **White Circle usage.** No per-event price is published, and the full reward ablation needs about 10–20k events.
   Please check the usage/credit page in the White Circle dashboard and tell me if that's fine. Until then I stay
   under a few thousand events.
2. **Devin usage.** I can't read the weekly percentage. I've used 2 sessions; please check before I start more.
3. **Leaderboard models beyond Mistral.** OpenRouter is reserved for base Glimmer. If you want other models
   (e.g. via free tiers) on the public leaderboard, say which.

## Next tasks (daytime, in priority order)

1. Serve base Glimmer; **harvest adaptive attacks on training seeds** (train families, seeds 100–114) and run
   the final **base evals** at once: core 0:30, hard 0:30, challenge, transfer, plain + expert.
2. Build SFT v2 (oracle 3.2k + teacher 471 + adaptive ×2) and **train SFT v2** on 1× B200.
3. Serve the adapter: same static evals + **adaptive eval (seeds 0:5, K=10)**, so the headline comparison
   is base vs expert-prompted base vs adapter.
4. If the adapter over-acts on question-only variants or misses held-out gains: offline GRPO on decision-point groups.
5. White Circle ablation at a scale your answer to item 1 allows; update WRITEUP_DRAFT.md.
