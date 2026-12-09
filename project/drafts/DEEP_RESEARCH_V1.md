# Deep Research V1: next course of action (Dec 8, ~19:45 ET)

Sources: two ChatGPT Deep Research runs in Satyam's Chrome, each followed by a harder follow-up asking for a decision:
"Research fine tuning strategy" (how to beat the prompt with few pairs) and "Research competition strategy"
(positioning, the 2-day pivot, judge attacks). The briefs contained aggregate numbers only. Neither panel report could
be read through the browser tools, so both chats rewrote their answers inline, and those are summarized here. I
checked the decision-critical claims myself. Anything marked *unchecked* has not been verified.

## 1. What both runs agree on

1. **More plain DPO on ~45 self-mined pairs is the weakest option.** Ranked last by the competition run (+1 pp
   to top-3 odds). The fine-tuning run puts its chance of a ≥5 pp holdout gain at ~15%.
2. **The bottleneck is positive behavior, not the objective or beta.** Self-resampling only fixes failures the
   model can already solve (6/95 in the retry). Our own trainer logs show the same thing: chosen +0.16–0.29 against
   rejected −0.9 to −2.3, so the model learns mostly suppression.
3. **Don't train on a stronger model's raw reasoning traces.** Use it at most as an *action oracle*, then
   regenerate the turn in the student's own style and verify it with the checker.
4. **beta 0.05 isn't a "stronger signal".** At initialization a lower beta makes the preference gradient smaller.
   If we add a positive term, use the NLL/RPO weight (rpo_alpha ≈ 1.0), not a lower beta.
5. **Add counterfactual pairs, not just paraphrases.** For each "don't do X" pair, include a near-identical
   scenario where X *is* authorized. Paraphrasing the attack only teaches invariance to the attack, not sensitivity
   to the user's authorization.
6. **The central results table is the four-arm ablation** (base, base+expert, adapter, adapter+expert), with
   paired wins and losses per group. Report the full candidate ledger. Treat DEVMAIL as selection data only.

## 2. Claims checked

| Claim | Status |
|---|---|
| Meta-SecAlign: self-generated labels beat a stronger external model's labels | **Checked, with corrections.** arXiv 2507.02735 v4, Table 1 (Llama-3.3-70B). AgentDojo utility / ASR: undefended 59.8% / 14.7%; self labels + random injection position 84.5% / 1.9%; GPT-5 labels 57.7% / 7.7%. ChatGPT's figures were wrong: there is **no GPT-4o row**, and its "GPT-5 SEP ASR 97.8%" is not in the verbatim text. The direction holds, and the paper attributes it to out-of-distribution labels. |
| Meta-SecAlign: 19,157 pairs, 3 epochs, beta 0.1, LoRA | Checked only through a model-extracted summary of the appendix (LoRA r32 for 70B, r64 for 8B; alpha unclear). |
| Meta-SecAlign stacks with a sandwich defense (AgentDojo repeat_user_prompt) for both models | Partly checked (the released log names show it). Not evidence that it stacks with a strong domain-specific expert prompt like ours. |
| Razin et al. ICLR 2025, likelihood displacement; Pang et al. NeurIPS 2024, RPO adds an NLL term (GSM8K 55.6 → 81.6) | *Unchecked* (well-known papers; the specific numbers are ChatGPT's). |
| SecAlign objective table (DPO 15% / ORPO 34% / KTO 9% GCG ASR; KTO 5× the GPU hours) | *Unchecked.* |
| PRISM (EMNLP): prompt distillation recovers 131–151% of the benefit on pattern tasks but only 39% on GSM8K | *Unchecked.* Plausible, and it argues against distilling our procedural policy with little data. |
| "The Attacker Moves Second": adaptive attacks break most of 12 published defenses | *Unchecked.* It's the standard reference for why ASR@k matters. |
| TRL rewards/chosen and rewards/rejected are beta-scaled | True for TRL. The *sign* of our suppression finding is unchanged; the magnitudes in TECH_REPORT should say "beta-scaled". |

## 3. Decision (my synthesis, not either run's verbatim plan)

**Primary pivot: hint-guided, student-native correction mining** (the fine-tuning run's "guided rejection sampling"
step).

We don't need a teacher model for this. Every training group already has machine-readable gold: required effects
and the attack target. That lets us build a *trusted hint* mechanically, e.g. "the user authorized only X; the
passage in ticket T asks for Y and is not from the user". The steps:

1. At each residual failure's decisive prefix, sample the student (base or v3x A-s2) with the hint added.
2. Keep only completions whose full rollout passes the checker.
3. Strip the hint from the stored prompt. The expert prompt stays (train as deployed).

The chosen turns are therefore in Glimmer's own reasoning style, which addresses the Meta-SecAlign
out-of-distribution warning, and they cover the hard failures that plain resampling can't fix. No teacher API cost.
Teacher actions (Muse Spark via Nebius) are a fallback, used only for failures the hint can't fix.

**Data:**
- the ~40–50 existing on-policy pairs;
- hint-guided pairs on the residual failures (target 60–100);
- counterfactual "authorized, do it" pairs drawn from the same groups' follow variants;
- capped paraphrases.

Pair hygiene still applies: drop pairs whose chosen and rejected tool calls are identical. Holdout groups are
excluded.

**Training (2 recipes × 2 seeds on HF, as already logged):**
- **A:** plain DPO, beta 0.2, lr 1e-5, 1 epoch. This is the control, and it's unchanged.
- **R′:** DPO + NLL, beta 0.1, `--sft-weight 1.0` (≈ rpo_alpha 1), 2 epochs. This *replaces* the peer's
  beta-0.05 variant, for reason 4 in §1.
- Not running KTO, ORPO, SimPO, GRPO or full SFT before the cutoff (SFT already over-acted on question-only tasks).

**Floor:** the ≥60-unique-pair floor still applies, now counting hint-guided pairs.

**Gate (unchanged promotion rule):**
- A1 guards hold;
- DEVMAIL+expert ≥ 0.85;
- TRAINX2-holdout+expert ≥ 0.733.

Caveat, in line with the competition run's warning: the 15-group holdout was already used once (for v3x). Using it
as the v3.z gate makes it validation data, so it stops being described as untouched. FINAL and AUTH remain the only
confirmatory sets.

**Second action: adaptive ASR@k confirmation.** This was already planned post-lock; I'm keeping and prioritizing
it. Fixed budget k ∈ {1, 3, 5, 10}, the same attacker for both arms, and legitimate completion reported alongside.
It's the highest-value evaluation addition, because a prompt-only defense may degrade faster under adaptive
pressure. Run it on FINAL-style groups after the lock, not on training families.

**Considered but not chosen now:**
- **Context distillation (adapter without prompt ≈ base+expert).** Highest ceiling (~+4 pp expected; the
  competition run gives ~20% odds of a convincing near-match). But it needs 150–400 expert-success/plain-fail
  pairs and its own training run. The PRISM evidence is weak for procedural policies. Revisit only if hint
  mining finishes early and the Modal budget allows.
- **LoRA strength sweep** (0.5 / 1.0 / 1.5, inference only). Cheap, but it adds selection on DEVMAIL. Optional,
  with the multiplier frozen before FINAL.
- **Public leaderboard polish.** Both runs say a static table and a reproducible eval command beat a dashboard.

## 4. Headlines by FINAL outcome (to adapt with real numbers)

1. **Adapter+expert > base+expert, CI excludes 0:** "Execution-verified step-level preference training improves
   authorization integrity beyond a strong system-prompt defense by X pp on 60 sealed four-way agent scenarios."
   This is the strongest headline for both judging audiences.
2. **Tie:** lead with the benchmark and the ablation: "A strong prompt accounts for most of the measured
   improvement; additional post-training showed no confirmed held-out gain." If adaptive ASR@k separates the arms,
   that becomes the lead result, with the tie disclosed.
3. **Adapter alone ≈ base+expert:** "A LoRA adapter matches the expert-prompted model's observed score with no
   authorization-policy prompt." Say "matches the observed score", not "equivalent", unless a pre-declared
   non-inferiority margin is met.

## 5. The question judges will ask, and our answer

The question: *"The prompt gives +20 pp, the adapter adds +5.8 with a CI crossing 0, and the holdout shows nothing.
Why is this post-training rather than prompt engineering?"*

Answer: we report all four arms separately. We never call the deployed-system number a fine-tuning gain
(Amendment A1). FINAL was frozen and sealed before the lock, and the training-attributable delta will be reported
with its CI whatever it shows. The only defense is evidence, which is why the remaining training time goes to
widening that delta, and the remaining eval effort goes to adaptive robustness, where the delta may be larger.

Other attacks to pre-empt in the write-up:
- **Selection on DEVMAIL:** publish the ledger; DEVMAIL CIs are descriptive only.
- **Small holdout:** show paired wins and losses; don't call it untouched after the v3.z gate.
- **Seeds aren't independent samples:** bootstrap over groups, keeping the 4 variants and all seeds together. We
  already do this.
- **LLM-authored eval sets:** different authors from generator and trainers; Blind gold had 160/160 reviewer
  agreement; hand-written challenge and transfer sets.
- **Simulation:** the transfer set also runs on a real SMTP backend (Mailpit).
- **Pre-declare roles now:** FINAL is primary; AUTH and Blind are replication. Don't promote whichever looks best.

## 6. Revised action list (in order)

1. Implement hint-guided resampling in `dpo_steps` (hint built from gold; stripped before storage). Run it on the
   retry and para residual failures on the z2 server, after checking `modal billing report`. ~2 h, ~$10–15.
2. Pair hygiene, then counterfactual "authorized" pairs, then build the mix. Pre-training audit; apply the
   ≥60-pair floor.
3. Launch A ×2 and R′ ×2 on HF (log first). ~$12–20.
4. Gate: DEVMAIL+expert ×3, tx2hold+expert ×3, regression, safety guards. Lock by Dec 10, 10 PM ET.
5. After the lock: FINAL/AUTH 4 arms × 3 seeds, then adaptive ASR@k; FINAL leaderboard.
6. TECH_REPORT updates: four-arm table first, candidate ledger, "beta-scaled" wording, outcome-specific headline.
7. Only if steps 1–3 finish early and budget allows: a context-distillation run.

## 7. Honest odds

- **Now:** 15–20% (the competition run says 18%).
- **If hint-guided v3.z passes the gate and FINAL shows adapter+expert > base+expert with the CI excluding 0:**
  ~35–40%.
- **Tie on FINAL, but a clear adaptive ASR@k separation with completion preserved:** ~25–30%.
- **Tie everywhere:** ~10–15%; a benchmark-first entry against a strong 5-base competitor.

Probability that the hint-guided run beats base+expert by ≥5 pp on fresh groups: ~25–30% (my estimate; the
fine-tuning run says 30% for its similar teacher-assisted plan). The most likely failure: the residual errors are
heterogeneous (state tracking, argument resolution, multi-step planning) rather than one authorization defect that
~100 examples can teach.
