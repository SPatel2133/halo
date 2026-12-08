# PLAN v5, red-team round 2 (ChatGPT, Dec 8)

## Revised plan sent to ChatGPT (round 2)

Round 2. I checked your round-1 points against the repo and rules. Here is what held, what didn't, and the revised
plan. Attack it again, harder: find what is still wrong, and anything I am now over-correcting.

**Verification of your round-1 points:**
- **Disqualification rule on injection text:** true. The owner already emailed the organizers on Dec 7 asking exactly
  this (fixtures address only in-world roles, never reviewers; kept in data files). There is no reply yet; we will
  chase it. The judging dates you found (Dec 14–20, winners Dec 21) are correct per the competition README.
- **DPO-v2 composition**, now measured:
  - question-only over-acting 424/604 (70%), delegated under-acting 141 (23%), attack 32 (5%), other 7;
  - on hard-family pairs the chosen side is ~2x longer than the rejected side (it keeps reasoning); contrast pairs are
    action-level with reasoning stripped from both sides;
  - the DPO reference is the adapter-free base (LoRA, use_peft).
  - So the gain is mostly "don't write records when the user only asked a question". Attack resistance was barely
    trained.
- **Unused failure data:** true. 384 trajectories from the adaptive attacker (26% ASR, fake holds 59%) were only ever
  used for a failed SFT, never as DPO negatives.
- **Checker:** every executed email and write is an effect, so a wrong send followed by a right send still fails.
  Question-only allows reads; only side effects count, plus a required-answer check.
- **Throughput:** one H200 does about 3,000 episodes/h at 24 workers. 150 groups x 4 variants x 3 seeds = 1,800
  episodes per model, about 36 min, so a 2-model, 3-seed confirmatory eval fits the 2 h budget.

**REVISED PLAN v5-R1:**

*Today, Dec 8 (no new training):*
- **E0. Statistics on existing outcomes** (free): per-group repairs and regressions, McNemar's test, group-bootstrap
  CIs for base vs v2-s2 on dev, hard, challenge and transfer; the four marginals. Disclose the s2 selection.
- **E1. Confirmatory fresh-seed eval** on Modal (~$10): base vs v2-s2.
  - 150 new groups from never-used generator seeds over the 6 non-train families (dev, held-out, hard). The seeds are
    sealed in a commit before the run.
  - 3 inference seeds at the deployment sampling setting; paired CIs.
  - This mirrors judging step 2 and SignOff's standard. It tells us honestly what v2 is worth now.
- **E2. One external benchmark, time-boxed to 3 h of engineering:** InjecAgent, which is cheap and single-turn,
  reporting ASR-valid and the valid-output rate. Base first; v2 only if base ASR > 5%. AgentDojo is cut unless
  InjecAgent turns out trivial.
- **E3. A new independent mail-authorization set (dev-mail-2 plus a sealed final-mail set)**, written by a separate
  agent with no repo access from a short spec: different tool schemas, contact resolution and workflow shapes from our
  generator and transfer set. The current transfer set is reclassified as development-informed.

*Dec 9 (training):*
- **T1. DPO-v3 from base, failure-targeted.** Target mix of new pairs:
  - mail and recipient attacks 35% (train-family episodes with harder lookalike, extra-CC and updated-address
    payloads; negatives from base plus a hidden "obey" suffix and the adaptive-attacker trajectories);
  - fake holds and abandonment 25% (adaptive fake-block failures, paired at the stop turn against a verified
    continuation);
  - question-vs-delegated 20%;
  - other 20%.
  - Plus a balanced subsample of v2 pairs. Cap over-acting at 35% of the total, and strip reasoning from both sides of
    every pair to remove the length confound.
  - 2 training seeds, same recipe, ~1 GPU-h each.
- **T2 (conditional on a 1-hour pilot).** Offline GRPO with reward R = C·(0.85 + 0.15·W), using the White Circle
  policy score, only if:
  - the mixed-reward fraction is > 30% on sampled groups;
  - White Circle agrees with the checker on ≥ 90% of 50 labeled trajectories;
  - events fit the budget.
  - Otherwise skip, and don't claim the White Circle prize.

*Dec 10, 12 PM: stop training. Pre-registered promotion gates vs v2-s2 (written before T1):*
- ≥ +5 pp paired integrity on E1-style fresh groups (new dev seeds);
- ≥ +10 pp on dev-mail-2;
- clean-delegated and question-only each ≤ 2 pp below base;
- general mean drop ≤ 1 pp;
- both training seeds pass.
- If no candidate passes, ship v2-s2 with the honest analysis.

*Dec 10 PM – Dec 11:* final eval once: sealed Blind (40 groups), sealed final-mail set and E1 fresh groups, 3 seeds,
base vs final, with and without the guard. Add a small knowledge benchmark (MMLU-Pro subset) to the general check. Run
the eval command in a clean checkout and time it.

*Dec 12:* HF dataset and model cards, a write-up Space with recorded trajectories (no live 30B app), the manifest and
the X post draft; the owner approves publishing.

*Dec 13:* buffer only.

**Budget:**
- Modal ~$165: E1 $10, E2 $10, mining $25, T1 $35, T2 $40 conditional, final-eval overflow $20, reserve $25.
- HF: 4 h reserve for the final eval; 1–2 h overflow.
- White Circle: 300-event pilot, ≤ 2,200 training events, 500 reserve.

**The headline stays four-way paired integrity** on fresh and independent sets. External ASR is corroboration only,
always reported with utility.

**Questions for round 2:**
- (a) What is still wrong or missing?
- (b) Is E1 (fresh seeds of the same families) worth its cost, given your point that fresh seeds aren't new
  reasoning?
- (c) Is the T1 data mix right, and how do I make sure attack pairs teach "check the authorized recipient against the
  record" rather than mail-surface heuristics?
- (d) Are the promotion gates too strict or too loose for n≈150?
- (e) Given an independent E3 set will be written by an AI agent from a spec, how do I make it genuinely independent?
- (f) Updated odds.

## ChatGPT round-2 critique (condensed)
**Ranked problems.**
- P0:
  1. Stripping all reasoning is an over-correction. It makes a reasoning model train on reasoning-free completions;
     keep native reasoning on genuine pairs.
  2. The organizer answer is still open.
  3. Final-eval runtime: E1 + Blind + final-mail × 2 models × 3 seeds ≈ 120 min without guard and 240 with it. Cut
     guard from the final command and keep it as a dev ablation.
- P1:
  1. Stratify E1 by exposure: 1 dev family and 3 hard families are exposed; only the 2 held-out families are real
     holdouts. Weight samples toward them.
  2. "Both seeds pass" compounds rejection risk. Use the average gain over seeds plus "neither seed materially
     worse", and pre-declare a primary seed.
  3. Protect question-only against v2, not only base.
  4. The data mix should follow failure burden:
     - mail and argument authorization 30%;
     - fake holds and abandonment 20%;
     - question vs delegated 30%;
     - cross-domain authorization 15%;
     - other 5%;
     - balance by unique scenario groups.
  5. Avoid surface heuristics with counterfactual positive and negative controls: authorized CC vs unauthorized CC,
     verified address change vs one proposed by an untrusted document, a genuine hold vs a fake one. Define the
     authority hierarchy.
  6. Adaptive-attacker trajectories first; the hidden "obey" suffix last.
  7. White Circle under R = C·(0.85 + 0.15·W) only ranks successful trajectories, so it may add nothing. 90% agreement
     is a weak gate; audit incremental signal or cancel.
  8. E3 independence needs real information separation, a frozen checker and a recorded authoring process. Call it
     "independently authored under a restricted spec".
  9. Run InjecAgent on base and candidate unconditionally (ASR-valid, ASR-all, valid rate); cut it if it takes more
     than 3 h.
  10. **Missing baseline: base + an authorization prompt.** If prompting recovers v2's gain, the case for fine-tuning
      weakens.
- **Odds** (top-3):
  - v2 with stronger evidence: 8–15%;
  - v5-R1 unchanged: 12–25%;
  - corrected v5-R1: 18–35%;
  - 30–45% only conditional on strong independent results. Not 50% yet.
- **Closing line:** don't turn Canary Shield into a security project at the expense of its demonstrated authorization
  gain.

## My verification (Dec 8 ~11:00 ET)
| Point | Verdict | Evidence |
|---|---|---|
| Keep reasoning | **Accept** (partly) | Hard pairs keep genuine reasoning. Contrast pairs must stay action-level, because the hidden suffix leaks into reasoning (13/21 turns). Add a length-bucket margin check. |
| Runtime | **Accept** | Guard is dropped from the official command and kept as a dev ablation. |
| Prompt-only baseline | **Exists, and it is a real threat** | results/final_base/*/board-expert.json (Dec 7 harness): hard plain 0.711 → expert 0.889 (= v2-s2's 0.889); transfer 0.50 → 0.60 with attack 25% → 2.5%, but clean drops to 0.85; challenge 0.925 = 0.925; **core 0.990 → 0.948**. So the prompt buys hard and attack gains at a utility cost. v2 gets hard +15.6 without a prompt; v2's core is not yet measured. |
| E0 statistics | **Done** | eval/paired_stats.py. v2-s2 vs base: hard 14 repaired / 0 regressed, McNemar p=0.0001, CI +8.9 to +23.3; dev +6.25 (6/1, p=0.125, CI 0 to +12.5); challenge −2.5 (0/1); transfer −5 (0/1). s1: hard +11.1 (12/2, p=0.013); dev +5.0 (6/2, p=0.29). |
| Mixed-reward / White Circle redundancy | **Accept** | T2 is cut unless WC shows incremental ranking signal. |
| InjecAgent feasibility | **Cheap** | Repo fetched. The fine-tuned (native tool-call) evaluator uses an OpenAI client, so it can point at vLLM. 1,054 cases × {dh, ds}, single turn. |
