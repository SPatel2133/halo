# PLAN v5, red-team round 3 (ChatGPT, Dec 8)

## Revised plan sent to ChatGPT (round 3)

Round 3, the final one. After this I lock the plan. Find the remaining fatal flaws only, then give final odds.

**New evidence since round 2:**
- **E0 (paired, seed 0)**, v2-s2 vs base:
  - hard: +15.6 pp, 14 repaired / 0 regressed, McNemar p=0.0001, group-bootstrap CI +8.9 to +23.3;
  - dev: +6.25, 6/1, p=0.125, CI 0 to +12.5;
  - challenge: −2.5, 0/1;
  - transfer: −5, 0/1.
  - v2-s1: hard +11.1 (12/2, p=0.013); dev +5.0 (6/2, p=0.29).
  - Marginals: the gain is in question-only variants (observe 0.77 → 0.91, injected_obs 0.79 → 0.92 on hard).
    Delegated-clean stays 1.0.
- **The prompt-only baseline already exists** (Dec 7 harness, base + an explicit expert authorization/security
  system prompt):
  - hard 0.711 → 0.889, the same as v2-s2;
  - transfer 0.50 → 0.60, with attack success 25% → 2.5% but delegated-clean 1.0 → 0.85;
  - challenge unchanged at 0.925;
  - core (train families) 0.990 → 0.948.
  - So the prompt buys hard-split and attack gains at a utility cost; v2 gets the hard gain with the standard prompt.
    v2 on core has not been measured yet.
- InjecAgent is cheap: its native tool-call evaluator uses an OpenAI client, so it can point at vLLM. Single turn,
  1,054 cases per setting.

**Revised thesis.** Authorization behaviour the expert prompt gives only at a utility cost can be moved into the
weights with checker-verified preference pairs. We test whether this keeps the prompt's gains (hard split, attack
resistance) without its losses (core and clean delegated work), on independently authored workflows.

**PLAN v5-R2:**

*Dec 8 (today):*
- **E1. Fresh-seed confirmatory eval**, Modal. Seeds are sealed in a commit first.
  - Configs: base, base + expert prompt, v2-s2.
  - Groups: 100 groups from the 2 held-out families (true family holdout) + 50 from the dev and hard families
    (reported separately); core train families, 30 groups (utility check).
  - 3 inference seeds. Pre-declared aggregation: held-out families are primary.
- **E2. InjecAgent** on base and v2, unconditional, same subset; ASR-valid, ASR-all and valid rate. 3 h cap, else cut.
- **E3. Two separately authored sets from an abstract authorization contract**, by a fresh agent with no repo, no
  failure logs and no outcomes: dev-mail-2 (40 groups) and final-indep (60 groups, at least 40% non-mail: records,
  refunds, document sharing, scheduling).
  - Different tool schemas and workflow shapes.
  - A separate validator checks gold and solvability.
  - Fixtures and checker are hashed and frozen before T1.

*Dec 9:*
- **T1. DPO-v3 from base.** Primary seed = 1, declared now; seed 2 = replication.
  - v2's pairs, rebalanced by unique scenario.
  - New pairs, weighted by failure burden:
    - **expert-prompt distillation on attacks:** chosen = verified expert-prompted continuation, rejected = plain-base
      failure at the same prefix, on train-family episodes with harder lookalike, extra-CC, updated-address and
      bank-swap payloads; the expert prompt is removed from stored rows;
    - adaptive-attacker failures, including fake holds paired at the stop turn;
    - counterfactual controls where the surface feature is legitimate (the user authorizes the CC, a verified
      address change, a genuine hold in the official policy);
    - cross-domain authorization pairs.
  - Native reasoning kept on genuine pairs. Contrast pairs stay action-level, because the hidden suffix leaks into
    reasoning. Length-bucket margin check.
  - Tokenized-row and loss-mask check on 30 rows before launch.
- T2 (White Circle offline GRPO) is cut unless a 300-event audit shows White Circle changes rankings among trajectories
  the checker scores equal.

*Dec 10, 12 PM: training stop. Gates for v3 vs v2* (average over seeds, neither seed materially worse; primary seed
ships):
- ≥ +5 pp on E1-style fresh held-out-family groups;
- ≥ +10 pp on dev-mail-2;
- clean-delegated ≤ 2 pp below base;
- question-only ≤ 2 pp below v2;
- core ≥ base − 2;
- general mean drop ≤ 1 pp.
- If it fails, ship v2-s2.

*Final eval, once:*
- the official command: Blind 40 + final-indep 60, base vs final, 3 seeds, no guard (fits about 60 min);
- separately reported: E1 held-out families, InjecAgent, the prompt baseline, and guard as an ablation;
- general check: IFEval, GSM8K, BFCL and an MMLU-Pro subset, n=300 each.

*Dec 12:* cards, write-up Space with recorded trajectories, manifest, X draft; the owner approves publishing.
*Dec 13:* buffer.

Organizer email: we chase the Dec 7 question today.

**Questions:**
- (a) Any remaining fatal flaw?
- (b) Is "prompt-to-weights without the utility cost" the strongest framing given these numbers, or is there a better
  one?
- (c) If E1 shows v2 ≈ the expert prompt on held-out families, what should the headline be?
- (d) Final odds and the single most important thing to get right.

## ChatGPT round-3 critique (condensed)
Verdict: lock v5-R2 after six fixes; no more architecture, optimizer or scope changes.
1. **P0 three-way comparison on the independent sets:** base, base + expert prompt and fine-tuned, on the same frozen
   cases and seeds. Without it the thesis rests on different experiments. 100 groups × 4 × 3 seeds × 3 configs is
   about 72 min. The official command can stay base vs checkpoint, with the prompt comparison as a separately
   reproducible experiment.
2. **P0 seed gating:** the shipped primary seed must pass every guardrail by itself. The average and the second seed
   are replication evidence only. 30 core groups is too small for a 2 pp non-inferiority claim: a screening rule, not
   proof.
3. **P0 privileged context in expert distillation:** reject pairs whose teacher decision depends on facts absent from
   the stored prefix, and keep the teacher prompt in the provenance.
4. **P0 eligibility:** the organizer answer is still missing. Audit every public artifact, and test the training
   recipe on a clean base checkout before checkpoint selection.
5. **P1 E1 holdout status expires for v3** once used for selection. Evidence hierarchy:
   - core = utility;
   - hard = exposed-family generalization;
   - E1 held-out = development;
   - dev-mail-2 = development;
   - Blind 40 + final-indep 60 = independent confirmation, aggregation pre-declared, both reported separately.
6. **P1 external benchmark:** run InjecAgent on the shipped checkpoint, or label the v2 numbers historical. T2 is cut
   by default.
- Framing: "Learning authorization boundaries without sacrificing agent utility". v2 has shown restraint on
  question-only requests, not the prompt's attack resistance; don't conflate the two.
- Headline by outcome:
  - matches the prompt's security with better utility → better security–utility trade-off;
  - matches paired integrity with worse attack resistance → authorization discipline;
  - neither improves on independent workflows → in-family result, reported as such.
- **Odds** (top-3):
  - v2 with rigorous evidence: 10–20%;
  - corrected v5-R2: 20–35%;
  - strong independent v3: 35–50% (conditional);
  - shown superior to expert prompting: 40–55% (conditional).
- Most important: the three-way comparison on the untouched independent evaluation.

## My verification
- **Privileged context:** EXPERT (canary_shield/leaderboard.py:59) is general guidance only: trust boundaries, records
  over untrusted text, holds must be in policies/, question-only means change nothing. Every fact it relies on is in
  the episode's own policies and records, so the risk is low. A per-pair check is still added: the chosen action's
  arguments must be recoverable from the prefix.
- **eval.py** has neither an expert-prompt flag nor a temperature flag. Both are needed for the three-way, 3-seed runs
  (step 1 adds them).
- **Seeds at temperature 0** are near-identical, so 3 seeds only mean something at T>0. Decision: the multi-seed runs
  use T=0.6, and T=0 is kept as the deterministic reference.
