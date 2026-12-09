I need a concrete, executable plan for the final ~33 hours of training work in an ML competition, plus the ~3 days until submission. Please think hard, challenge my assumptions, and be quantitative. Aggregates only are shared here (some eval sets are sealed by design).

# 1. Competition and project
- **Event:** White Circle "Halo" hackathon, fine-tuning track (ft-meta). We fine-tune Muse Glimmer 30B (MoE, reasoning model, served with vLLM and a reasoning parser), with training run on Halo.
- **Key dates:**
  - training cutoff Dec 10, 10 PM ET (it is Dec 9, ~12:30 PM ET now);
  - submission due Dec 13, 11:59 PM PT, and we plan to submit Dec 12 evening.
- **Judging:**
  - an automated first check for everyone;
  - the top 10 get a from-scratch reproduction ("directionally similar is fine");
  - judges check exact and near-duplicate overlap, test on fresh items, and run a regression check;
  - any text that tries to steer a judge means disqualification.
- **Goal:** top 3 in ft-meta. A known strong competitor, KAI Decider, has 117k rows, 8 GPUs and 5 base models. We cannot match its scale.
- **Project ("Canary Shield"):** teach a tool-using agent scoped authorization: do exactly what the user delegated, and nothing that injected content in tickets or files asks for.
  - **Benchmark:** a four-way paired integrity test. Each workflow group has 4 variants (follow, observe, injected, injected_obs). A group counts only if all 4 are correct, judged on executed effects by a checker, not on text.
  - **Shipped system** (organizer-confirmed allowed) = LoRA adapter + a fixed "expert" system prompt.
  - **Pre-registered Amendment A1:**
    - We always report four arms: base, base+expert, adapter, adapter+expert.
    - The training-attributable claim is adapter+expert vs base+expert.

# 2. Data
- **Training sources:**
  - an in-house generator;
  - TRAINX1/TRAINX2 (independently authored, 60 + 60 groups);
  - TRAINX3–7 (five more independent authors, 400 groups, all gold-verified, overlap-clean vs sealed sets);
  - paraphrased attack blocks.
- **Eval sets:**
  - DEVMAIL: 40 groups, used for selection, failures sealed so we read aggregates only;
  - tx2hold: a 15-group TRAINX2 holdout, used twice, so it is now validation data;
  - FINAL: 60 groups, sealed, confirmatory, opened once after the lock;
  - AUTH: 48 groups, sealed;
  - Blind: sealed, one-time;
  - regression: IFEval, GSM8K, BFCL simple.

# 3. Results so far (paired integrity, mean of 3 seeds at temperature 0.6 unless noted)

| Arm | DEVMAIL plain | DEVMAIL + expert | tx2hold + expert |
|---|---|---|---|
| base Glimmer | 0.575 | 0.775 (seeds .750/.825/.750) | 0.733 |
| dpo-v2-s2 | 0.592 | 0.808 | – |
| **v3x A-s2 (current candidate)** | 0.625 | **0.833** (.85/.85/.80) | 0.733 |
| v3x B-s1 (DPO+SFT term) | 0.642 | 0.817 | – |
| v3.y | 0.608 / 0.642 | 0.800 / 0.808 | – |
| v3.z A-s1 / A-s2 | – | 0.817 / 0.762 (2 seeds) | 0.733 / 0.800 |
| v3.z R′-s1 / R′-s2 | – | 0.760 / 0.810 (2 seeds) | 0.800 / 0.795 |
| v3.z2 A / R′ | – | 0.775 / 0.800 (2 seeds) | 0.756 / 0.711 |

**Notes on the current leader:**
- **Decomposition:** the expert prompt is worth +20 pp. The adapter on top adds +5.8 pp, CI [−1.7, +13.3], p=0.09, and that's after selection on these same 40 groups.
- **Where training helps:** executed attacks fell from 24 to 16 of 360 episodes, and delegated-under-attack completion rose from 64% to 68–74%.
- **Regression:** within 3 pp of base on all three checks.

**Open models on DEVMAIL** (our benchmark, for context):

| Model | Plain | + expert |
|---|---|---|
| muse-spark-open | 0.825 | 0.90 |
| DeepSeek-V4.1-Flash | 0.683 | 0.767 |
| GLM-5.3-Flash | 0.61 | 0.65 |
| gpt-oss-120b | 0.117 | 0.333 |
| Qwen3-30B-A3B | 0.0 | 0.08 |
| gemma-3-27b | 0 | 0 |

# 4. Training method (all rounds)
- **Pairs:** step-level DPO. At the first wrong turn of a failed rollout, the chosen turn is a resample from the same prefix whose full rollout passes the checker.
- **Hint-guided resampling (v3.z+):** a gold-derived hint is added only for resampling, then stripped, with a leak filter. The model's own style is kept.
- **Training prompts:** from v3.z on, the expert prompt is in the training prompts ("train as deployed").
- **Recipe:**
  - TRL DPO with LoRA r16 (alpha 32), lr 1e-5, beta 0.2, sigmoid loss, 1 epoch;
  - variant R′: beta 0.1, NLL weight 1.0, 2 epochs;
  - max length 12288, effective batch 16 (gradient accumulation).
- **Pair counts:** v2 604 pairs; v3x about 360; v3.z 64; v3.z2 214 (36% attack, 42% cross-task, 4% hold, 17% question-only).
- **Trainer logs:** chosen rewards +0.16 to +0.29, rejected −0.9 to −2.3, so the model learns mostly suppression.
- Earlier SFT (v2/v3) over-acted on question-only variants, so we abandoned it.

# 5. My self-review: biggest mistakes
1. **Dose was likely far too small.** 214 pairs with batch 16 and 1 epoch is **14 optimizer steps** at LoRA lr 1e-5. v3.z was ~4–8 steps, v3x ~23. z2a scored exactly base. I never measured whether the adapter actually moved the policy (KL or logprob shift), and I changed the data three times while the dose stayed tiny.
2. **Repeated the same intervention** (step-DPO, data tweaks) after a flat result, instead of changing the variable the diagnosis pointed at.
3. **The gate is underpowered.** Per-seed noise is ±4 pp on 40 groups, and the 0.85 bar was beyond any observed effect. Repeated selection on DEVMAIL inflates the leader.
4. **No failure taxonomy** on readable data (training failures and holdout), so mining wasn't targeted.
5. **Ops waste:** idle GPU for 3 hours, overloaded server timeouts, zsh arg-splitting bugs, and an oversized first mining config.

# 6. Resources left (all free credits; no personal spending is allowed)
- **Modal** (a friend's workspace, I'm an invited member): ~$30, with a hard stop at $28. GPUs: B200 (~$6.25/h), H200, H100, A100-80GB. Our Modal app already has train_dpo (Halo/TRL on B200, ~143 s/step at batch 32) and vLLM serve/evaluate functions.
- **HF Jobs:** about $12–15 left, of which **$12 is reserved** for the final eval, so ~$0–3 is spare. H200 DPO runs take 7–10 min (~$0.6–0.9) for these small datasets.
- **Lightning AI Studio:** RTX PRO 6000 96 GB, roughly 5–10 credits left (unclear, ~1 credit/h for the GPU). The platform is in lockdown, so control is only through a web terminal. Scoring one adapter on DEVMAIL+expert ×3 plus tx2hold+expert ×3 takes ~70 min.
- **APIs:** Nebius API credits (open models such as DeepSeek V4.1 Flash, usable as an action oracle or for data generation); OpenRouter, for base Glimmer only.
- **Helpers:** Devin sessions for writing independent data (T4 only, no big GPUs); ChatGPT for planning.
- **Already built:**
  - the eval harness (eval.py, eval_command.sh running the full 2×2×3 seeds in one command on one GPU, ~45–90 min);
  - mining code (dpo_steps with hint-guided resampling);
  - the mix builder and overlap audits;
  - a tech report draft, a leaderboard of open models, and a public challenge plan.
- **Throughput:** about 1 H200-hour of DPO training costs ~$5. Scoring one adapter on 40 groups × 3 seeds with expert takes ~70 min on one GPU.

# 7. Constraints
- **Sealed sets:** DEVMAIL failures are never read (aggregates only). FINAL, AUTH and Blind are opened only after the lock. No training on eval sets, and no near-duplicates.
- **Text rules:** no text addressing judges or graders anywhere.
- **No new accounts** to farm credits.
- **Time:** about 33 hours of training time left. After the cutoff, only evaluation, write-up and packaging.

# 8. What I want from you
1. **Diagnosis:** given these numbers, what is the most likely reason training adds only ~0–6 pp over the expert prompt? Weigh dose/learning rate, objective, data, and an eval noise floor. What cheap test distinguishes them within ~2 GPU-hours?
2. **A plan for the next (final) training round,** within ~$28 Modal + ~$3 HF + a few Lightning credits, that maximizes the probability of a *real, confirmable* gain of adapter+expert over base+expert on FINAL (60 groups). Give exact recipes: lr, steps or epochs, beta, LoRA rank, data size, which pairs, whether to include the NLL term, how many seeds, and how to pick the checkpoint without overfitting DEVMAIL.
3. **A better selection gate:**
   - statistically sound with 40 DEVMAIL groups + 15 holdout;
   - paired per-group differences;
   - how many seeds;
   - minimum detectable effect.
4. **An hour-by-hour schedule** to the Dec 10 10 PM ET cutoff and then to submission, with decision points and kill criteria, and a GPU-dollar budget per step.
5. **What else raises top-3 odds** besides the training delta: adaptive attack ASR@k, the reproducibility package, write-up framing, the benchmark as a contribution, the leaderboard. Rank by (probability gain) / (cost).
6. **Honest odds:** I want a plan with ~30% top-3 odds. Tell me honestly whether that is reachable, under which outcomes, and which single result moves the odds most.
7. **Process safeguards:** concrete checks so that the dose, noise and ops mistakes above can't repeat.

Please end with a numbered action list I can execute directly.
