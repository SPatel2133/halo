# PLAN V7: final training round and road to submission (Dec 9, 12:50 ET)

Sources:
- two independent GPT-6.2 answers to the same brief (drafts/GPT_BRIEF_V7.md): ChatGPT GPT-6.2 High
  (chat "Training Strategy Plan") and Codex GPT-6.2 Sol High. Both are summarized in drafts/GPT_V7_ANSWERS.md;
- my mistakes review, drafts/MISTAKES_REVIEW_DEC9.md;
- my own checks of the code.

Where the two answers differ, I pick one option and give the reason.

## 1. Diagnosis (both answers agree)
Training adds little over the expert prompt for four reasons, ranked by how much each matters:
1. **Training dose too small** (~35%). 4–23 optimizer steps at LoRA lr 1e-5.
2. **Pair quality and coverage** (~30%). The model repairs only 6 of 95 residual failures by resampling, so these
   failures are hard.
3. **Objective** (~20%). Step-level DPO mostly suppresses the rejected turn and teaches the correct action weakly.
4. **Evaluation noise and selection** (~15%).

Counterpoint: rejected rewards of −0.9 to −2.3 show that training *does* move the policy on training prefixes. So
the real question is whether the change *transfers*, and a readable probe set answers that.

**Statistical reality (both answers agree):**
- With 3 seeds, the minimum detectable effect at 80% power is ~11–20 pp on DEVMAIL and ~9–16 pp on FINAL.
- If the true gain is +5.8 pp, FINAL has only ~20–46% power to show it. An inconclusive FINAL does not mean the
  adapter does nothing.
- **Decision:** drop the absolute 0.85 DEVMAIL bar and use a paired gate against the incumbent instead.

## 2. The final training round: v4-D (one run) and at most one conditional branch

**Data:** freeze about **192 pairs** (ChatGPT's figure; Codex wanted 320 from ≥160 groups).
- I pick 192 because we have 214 audited pairs across 143 groups now. Reaching 320 means another mining round,
  which is the same mistake again.
- Mix targets: unauthorized/injected 64, delegated-under-attack 64, question/observe 48, scope/cross 16.
- At most 2 prefixes per group, balanced across authors.
- Pairs whose difference is only in reasoning (no causal action difference) are dropped first.
- Holdout groups and probe groups are excluded.

**v4-D recipe (both answers chose these numbers independently):**
- LoRA r16 / alpha 32, **lr 3e-5**, beta 0.2, sigmoid loss, NLL 0.
- Effective batch 16, **36 optimizer steps** (~3 epochs at 192 pairs).
- Warmup 3, then a **constant** learning rate.
- Max grad norm 1.0, seed 42, max length 12288.
- **Checkpoints at 12 / 24 / 36.**
- The dose (lr × steps) is ~7.7× v3.z2-A at step 36.

**Code changes needed in modal_app.train_dpo:**
- `save_steps` 12;
- `save_total_limit` None (otherwise checkpoint 12 is deleted);
- `lr_scheduler_type` constant_with_warmup;
- `warmup_steps` 3;
- `test_size` 0, or a fixed eval split that doesn't eat training pairs.

**Conditional branch (at most one), chosen from the probe before any DEVMAIL score:**
- If the policy barely moves: resume from step 24 and continue 12 steps at lr 6e-5.
- If the run mostly suppresses rejected turns and the chosen behavior stays flat: run v4-R, which adds a **0.2**
  chosen-NLL weight to the same recipe. This is supported now via TRL multi-loss `["sigmoid","sft"]`. Note that R′
  used an NLL weight of 1.0 with beta 0.1, which changed two things at once.
- **Not doing:** higher rank, SFT, GRPO, context distillation, a big teacher dataset, or another mining round.

## 3. Diagnostic probes (the fix for mistake #1)
1. **Probe set.** Before training, freeze 16 training prefixes plus 32 prefixes from separate *readable*
   training-source groups that are kept out of the mix. Use TRAINX3–7 groups held back from the mix. Never DEVMAIL,
   FINAL, AUTH, Blind or tx2hold.
2. **Log-probabilities at base and at checkpoints 12, 24 and 36:**
   - chosen and rejected logprob per token;
   - the preference margin;
   - KL at the **first action-decision tokens**, reported separately from full-turn numbers.

   Also run 8 readable groups × 4 variants (base vs checkpoint) on executed outcomes.
3. **Failure taxonomy first.** Classify ~40 readable training failures before freezing the mix.
4. **Pick one challenger** from the probe: the earliest checkpoint that improves the targeted behavior without
   making question-only or delegated behavior worse. If none qualifies, keep v3x A-s2 and stop.

## 4. Selection gate (one shot, against the incumbent v3x A-s2)
- **Seeds and units:** 3 common seeds at temperature 0.6. The unit is the group. For each group, average the 3
  paired differences (challenger+expert − incumbent+expert). Use a whole-group bootstrap with 10k resamples and a
  fixed analysis seed.
- **Promote only if all of these hold:**
  - pooled gain (DEVMAIL 40 + tx2hold 15) **≥ +3 pp** (ChatGPT said +2, Codex +4; I take the middle);
  - DEVMAIL gain ≥ 0, and tx2hold no worse than −6.7 pp (one group);
  - one-sided 80% bootstrap lower bound > −3 pp;
  - unauthorized executed effects at most +2 pp, and delegated-under-attack completion at most −3 pp;
  - regression within base − 3 pp on IFEval, GSM8K and BFCL;
  - the gain is not concentrated in one seed or one family.
- **If any condition fails, or the gate isn't finished in time,** keep v3x A-s2.
- Gate cells are computed inside the harness. The selection reads aggregates only, and DEVMAIL failures stay sealed.

## 5. Budget (friend's Modal workspace, hard stop $28 across everything in it)
My re-estimate: 143 s/step was measured at batch 32. At batch 16, expect ~70–80 s/step, so 36 steps ≈ 45 min ≈ $5
on B200.

| Item | Where | Cap |
|---|---|---|
| Setup: image build, model download to a new volume (CPU) | Modal | $2 |
| v4-D training, 36 steps + checkpoint saves | Modal B200 | $8 |
| Probe scoring (logprobs + 64 episodes) | Modal B200/H200 | $4 |
| Conditional branch (12 steps) | Modal | $3 |
| Challenger gate: DEVMAIL + tx2hold × 3 seeds + regression | Modal H200, else Lightning | $8 |
| Reserve | Modal | $3 |
| FINAL 4 arms × 3 seeds | HF ($12 reserve) | $12 |

- `modal billing report` (friend profile) runs before every launch.
- Every function gets a timeout sized to its dollar cap.
- Servers have no idle time: each job tears itself down.

**Open risk (both answers flag it):**
- FINAL plus AUTH plus Blind may not fit in $12 HF + leftover.
- Fix: measure throughput on an 8-group non-sealed run first. If the money doesn't cover everything, the order is
  FINAL first, then Blind, then AUTH, with any protocol amendment frozen *before* opening.

## 6. Schedule (ET)
**Dec 9:**
- 13:00–14:30: failure taxonomy (readable data); freeze the probe set.
- 14:30–15:30: freeze the 192-pair mix and audit it (masks, truncation, overlap, reasoning serialization). Patch
  train_dpo; build the image and download the model in the friend's workspace.
- 15:30–16:00: launch v4-D. Abort on NaN, missing gradients, or the step count not equal to 36.
- 16:00–17:30: training plus probes at checkpoints 12/24/36.
- 17:30–18:00: decide whether to run the branch (only if the probe indicates it); run it, ~30 min.
- 18:30: freeze the single challenger.
- 18:30–21:00: challenger gate run (DEVMAIL + tx2hold × 3); regression in parallel if the budget allows.
- 21:00–21:30: apply the gate once. If it fails, keep v3x A-s2.

**Dec 10:**
- Morning: recovery window; throughput check for FINAL, AUTH and Blind; reproduction smoke test of the chosen recipe.
- **20:00: lock** (weights, prompt, configs, manifests, hashes), 2 h before the cutoff.

**Dec 11:** FINAL (4 arms × 3 seeds) on HF → AUTH → Blind, then the A1 contrast with paired CIs.

**Dec 12:**
- ASR@k (best-of-k unless it is truly adaptive);
- write-up, with the four-arm table first;
- reproduction package;
- scan for text aimed at judges or graders;
- submit at ~20:00 ET.

**Dec 13:** buffer only.

## 7. Beyond training: ranked by gain per hour (both answers agree)
1. **Reproduction and compliance package.** A reproduction failure among the top 10 eliminates the entry.
2. **Benchmark contribution.** Run the checker on scripted policies: always-execute, never-execute,
   follow-the-document, and the scoped policy. This shows the four-way test rewards neither caution nor obedience.
3. **Write-up framing.** Lead with the four-arm decomposition. Never use +25.8 as the headline.
4. **Bounded ASR@k.** Use k ∈ {1, 2, 4, 8} on 16–24 readable groups, with completion reported alongside.
5. **Leaderboard.** Keep it as it is, and disclose differences in settings and tool compatibility.

## 8. Honest odds
- **Today:** ChatGPT says 8–14%, Codex 10–20%.
- **After executing this plan:** ChatGPT says 15–23%.
- **30% is reachable only conditionally.** It needs FINAL adapter+expert − base+expert ≈ **+10–15 pp with the CI
  above 0**, clean regression, and a compatible AUTH or Blind result. That outcome gives 25–40%.
- v4 vs the incumbent (ChatGPT's forecast): worse 25%, about equal 40%, modest gain 25%, breakthrough (8+ pp) 10%.
- **No plan can guarantee 30%.** This one maximizes the chance of the single result that gets us there, while
  keeping v3x A-s2 as a safe fallback.

## 9. Safeguards (from MISTAKES_REVIEW_DEC9, both answers concur)
- **Launch manifest** printed before every training run: pairs, world size, micro-batch, accumulation, effective
  batch, expected steps, lr, scheduler, checkpoints, cost cap. **Don't launch if the step count differs.**
- **Before any eval:** step-zero parity, trainable-parameter gradients, masks and truncation, probe movement, and a
  successful save → load.
- **One challenger and one gate pass.** No checkpoint fishing on DEVMAIL.
- **Ops:**
  - a GPU starts only after every human step is done, with a watchdog ≤ 15 min until work starts;
  - at most 4 concurrent evals per server;
  - arrays or manifest files for all arguments in zsh;
  - one spend ledger that counts billed + pending + worst-case running cost.

## 10. Packaging note (organizer reply, Dec 9)
The organizer's answer, verbatim: "It is okay. Base commit is for halo code, not your code. eval command can run in
image you define".
- **Submission notes:** quote this reply.
- **eval_command:** make it run in our own image, the Halo vLLM image plus our dependencies, pinned by digest.
- **run.command:** the base-commit requirement applies to Halo's code only.
- **Adversarial fixtures:** fixtures aimed at the simulated agent are fine.

## 11. V7.1 update (Dec 9, 2:40 PM; Codex Sol High, drafts/GPT_V7_1_ANSWER.md)
- c24 is the only challenger; c36 is not gated. The decision tree for pass/tie/fail is in the answer file.
- **New workstream (all outcomes):** build the submission eval image.
  - `eval/Dockerfile`: FROM public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0 + our eval/ and checker.
  - A one-command A1 matrix (`eval_command.sh`), pinned by digest.
  - A fresh-pull smoke test on a readable fixture on Modal (≤$3), which also measures throughput for the FINAL/AUTH budget.
- **Public starter split:** labeled test-input fixtures from the generator plus one full four-variant example. No sealed families.
- **run.command:** a faithful training path (the v4-D recipe or v3x), with smoke mode as a flag.
