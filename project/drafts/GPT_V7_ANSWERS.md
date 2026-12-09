# GPT-6.2 answers to drafts/GPT_BRIEF_V7.md (Dec 9, ~12:40 ET), condensed

The full text is in Satyam's ChatGPT:
- **"Training Strategy Plan"** (GPT-6.2, High): chatgpt.com/c/6b199024-51fc-83e9-928d-930d34cccfda
- **Codex** (GPT-6.2 Sol, High): chatgpt.com/local/6b1991a8-aabc-83e9-b95b-054dced261bb. Its brief also told it
  to plan around actively spending the friend's Modal credits.

## Where both agree
- **Diagnosis:** dose is the top suspect but not the whole story. The rejected rewards show the policy already moves
  on the training set, so test whether the change *transfers*, using readable held-out probes.
- **Training:**
  - one primary run: LoRA r16/32, lr 3e-5, beta 0.2, NLL 0, effective batch 16, **36 steps**, constant learning
    rate after warmup, checkpoints 12/24/36, 1 seed;
  - at most one conditional branch: either + chosen-NLL 0.2, or a higher learning rate for 12 more steps;
  - no higher rank, no SFT, no GRPO, no distillation, no big teacher dataset.
- **Selection:**
  - select a checkpoint using **probes**, not DEVMAIL;
  - **one challenger**, one paired gate against v3x A-s2 on DEVMAIL + tx2hold, bootstrapped by whole group;
  - drop the absolute 0.85 bar.
- **Power:** the minimum detectable effect is ~9–16 pp on FINAL (60 groups). A true +5.8 pp has ~20–46% power, so
  an inconclusive FINAL is not a null result.
- **Beyond training:**
  - reproduction package, the benchmark as a contribution (scripted-policy demonstration), and four-arm framing all
    come before ASR@k and the leaderboard;
  - lead the write-up with the training contrast, not +25.8.
- **Odds:** 30% is reachable only conditionally, with FINAL +10–15 pp, CI > 0 and clean regression (25–40%).
  Today's odds are 8–14% (ChatGPT) or 10–20% (Codex); after the plan, 15–23% (ChatGPT).

## Where they differ (and what PLAN_V7 picks)

| Topic | ChatGPT | Codex | PLAN_V7 pick |
|---|---|---|---|
| Training data | 192 pairs | 320 pairs from ≥160 groups (needs top-up mining) | 192: we have 214 audited pairs; more mining repeats mistake #2 |
| Promotion gain over incumbent | +2 pp (70/30 DEVMAIL/tx2hold) | +4 pp pooled, 80% lower bound > −3 | +3 pp pooled, with Codex's guardrails |
| Lock time | Dec 10, 18:00 | Dec 10, 21:00 | 20:00 |
| Modal budget | train $12.5, branch $8, eval $5.75 | train $11.5, branch $4.5, locked eval $10 | re-estimated with batch-16 step time (≈ half of 143 s); see PLAN_V7 §5 |

## Risks both flagged that I confirmed
- **FINAL, AUTH and Blind may not fit the $12 HF reserve plus leftover money.** Measure throughput on 8 non-sealed
  groups before opening any sealed set.
- **The 143 s/step figure was measured at batch 32.** Our DPO uses accumulation 16 (checked in
  modal_app.train_dpo), so the steps should be cheaper.
- **train_dpo deletes early checkpoints.** It saves every 10 steps and keeps only 2, so checkpoint 12 would be lost
  unless the config is patched.
