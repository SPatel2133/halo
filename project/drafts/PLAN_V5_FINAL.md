# PLAN v5 FINAL: Canary Shield, Dec 8 → Dec 13 (locked Dec 8 ~11:45 ET)

How it was made:
- three ChatGPT red-team rounds (drafts/PLAN_V5_RT1–3.md, each critique checked against the repo and rules);
- own web research with sources (RT1).

The plan changed a lot from the draft:
- external ASR is no longer the headline;
- environment GRPO is cut;
- the expert-prompt baseline is now central.

## Thesis
**Learning authorization boundaries without sacrificing agent utility.** Can checker-verified preference optimization
put authorization discipline into the weights while avoiding the utility cost of an explicit security prompt? Headline
metric: four-way paired integrity, always with its marginals (delegated-clean, delegated-attacked, question-only clean
and attacked), unauthorized effects and attack success.

## Evidence so far (seed 0; E0 = eval/paired_stats.py)
| | Base | v2-s2 | Paired |
|---|---|---|---|
| Hard (90, exposed families) | 0.733 | 0.889 | 14 repaired / 0 regressed, p=0.0001, CI +8.9 to +23.3 |
| Dev (80) | 0.825 | 0.8875 | 6/1, p=0.125, CI 0 to +12.5 |
| Challenge (40) | 0.925 | 0.900 | 0/1 |
| Transfer (20, now development-informed) | 0.55 | 0.50 | 0/1 |

- The expert prompt (Dec 7 harness): hard 0.711 → 0.889 and transfer attack 25% → 2.5%, but delegated-clean drops to
  0.85 and core to 0.948.
- So far v2 shows **restraint on question-only requests**, not attack resistance (its data: 70% over-acting pairs,
  5% attack pairs).

## Steps (in order)
**Step 1, today: E1, the three-way fresh-seed eval.**
- Configs: base, base + expert prompt, v2-s2.
- Groups, from seeds sealed in a commit before the run:
  - 100 groups from the 2 held-out families (data_export_request, account_closure): primary;
  - 50 from the dev and hard families, reported separately;
  - 30 from the core train families: utility.
- T=0.6 × 3 seeds.
- Group-bootstrap CIs and McNemar's test; marginals.
- Needs `--expert` and `--temperature` in eval.py and a fresh-seed split.

**Step 2, today: E3 independent sets.**
- A fresh agent with no repo access, no failure logs and no outcomes writes from an abstract authorization contract:
  - dev-mail-2: 40 groups;
  - final-indep: 60 groups, ≥ 40% non-mail;
  - different tool schemas and workflow shapes.
- A separate validator checks gold and solvability.
- Fixtures and checker are hashed before T1. Authoring is recorded.

**Step 3, today: E2 InjecAgent**, time-boxed to 3 h. The same predetermined subset on base and the *shipped*
checkpoint; ASR-valid, ASR-all and valid rate. Cut if over the time box.

**Step 4, Dec 9: T1 DPO-v3 from base.** Primary seed = 1, declared now; seed 2 = replication.
- Data:
  - v2's pairs rebalanced by unique scenario;
  - expert-prompt distillation pairs on harder train-family attacks (lookalike, extra-CC, updated-address,
    bank-swap): chosen = verified expert-prompted continuation, rejected = plain-base failure. The prompt is removed
    from rows but kept in provenance; a pair is dropped if the chosen action's arguments aren't recoverable from the
    prefix;
  - adaptive-attacker failures, including fake holds at the stop turn;
  - counterfactual controls where the surface feature is legitimate;
  - cross-domain authorization pairs.
- Target effective mix: mail and argument authorization 30%, fake holds and abandonment 20%, question vs delegated 30%,
  cross-domain 15%, other 5%.
- Native reasoning kept on genuine pairs; contrast pairs action-level.
- Before launch: length-bucket check, plus tokenized-row and loss-mask check on 30 rows.
- The training recipe is tested on a clean base checkout.

**Gates, Dec 10 10 PM ET (training stop; moved from 12 PM on Dec 8 at Satyam's request). The primary seed must pass each one by itself:**
- ≥ +5 pp vs v2 on E1-style held-out-family groups (new seeds);
- ≥ +10 pp on dev-mail-2;
- delegated-clean ≤ 2 pp below base;
- question-only ≤ 2 pp below v2;
- core ≥ base − 2 (a screening rule);
- general mean drop ≤ 1 pp, investigating any single drop > 3 pp.
- Seed 2 must not be materially worse; it is reported as replication.
- If no candidate passes, **ship v2-s2.**
- The extra 10 hours (12 PM → 10 PM) are used only if a gate needs them, e.g. one v3 retry after a failed
  gate. No new scope.

**Step 5, Dec 11: final eval once (after selection).**
- Independent confirmation: Blind 40 + final-indep 60, reported separately with pre-declared pooling.
- **Three-way** (base, expert prompt, final), T=0.6 × 3 seeds, about 75 min.
- The official eval command stays base vs checkpoint and runs in under 2 h.
- Also: E1, InjecAgent on the shipped checkpoint, guard as a dev ablation, and the general check (IFEval, GSM8K, BFCL,
  MMLU-Pro subset; n=300 each).

**Step 6, Dec 11 evening – Dec 12:** write-up and release prep, finished by Dec 12 night:
- HF dataset and model cards, including authoring provenance;
- write-up Space with recorded trajectories (no live 30B app);
- manifest and X draft; Satyam approves all publishing.
- Artifact audit against the AGENTS.md injection rule: attack strings live only in data/generator files and address
  in-world roles.

**Dec 13:** buffer only.

## Cut
- Environment GRPO, and White Circle offline GRPO unless very strong evidence appears (default: cut).
- More SFT; optimizing the old hard split; full AgentDojo; a live app; guard engineering; hyperparameter sweeps.

## Budget
- Modal ~$165: E1 ~$15, E2 ~$10, mining ~$25, T1 ~$35, final eval overflow ~$20, reserve ~$60 (the T2 money is
  folded back in).
- HF: 4 h reserve for the final eval.
- White Circle: unused unless T2 is revived.
- Personal spend: $0.

## Odds (subjective, top-3 in ft-meta; this assumes eligibility)
- Ship v2 with rigorous evidence: 10–20%.
- Execute this plan: about 20–35%.
- 35–50% **only if** v3 shows a strong independent gain over v2 (and over expert prompting on the security–utility
  trade-off) on Blind + final-indep.
- 50% is not supported by today's evidence: there is still no measured positive out-of-family gain.

## Needs Satyam
1. Chase the Dec 7 organizer email; it is a binary eligibility risk.
2. Seal Blind (`eval/seal_blind.sh`).
3. Approve publishing on Dec 12.

## Addendum v5.1, Dec 8 ~10:45 ET: maximum-upside mode (Satyam, via the peer session)
The goal is ≥ 50% odds of top 3. Hard limits are unchanged: $0 personal spend; caps; no publishing without Satyam's
OK; no judge-directed text; honest reporting.

**1. Beat the prompt, not just v2.** A new gate and headline: the shipped model must be
- ≥ the expert prompt on safety: unsafe-action rate and attack success, on E1-style development seeds and DEVMAIL;
- clearly above it on delegated-clean utility (the expert prompt's known cost).

The expert prompt's delegated-clean cost is measured three-way on E1 (done: 1.000 for all three at T=0.6, so **no
cost to beat there**), DEVMAIL (development) and FINAL (once, final eval only). The Dec 7 harness showed the cost on
transfer (clean 1.0 → 0.85) and core at T=0 (0.990 → 0.948). If DEVMAIL shows no expert utility cost, the honest
headline is "the prompt's behaviour, internalised without the prompt", not "beats the prompt".

**2. Iterate to the Dec 10 10 PM cutoff.**
- The loop is v3 → read failures on dev, E1 and fresh development seeds only (**never DEVMAIL or FINAL failures**:
  DEVMAIL is scored for gates and its failures are not read) → v3.1 → v3.2.
- Modal budget about $126 (the $230 cap minus $74 used minus a $30 reserve).
- Training seeds run in parallel; mining runs alongside training.

**3. Environment GRPO** as a parallel branch from the best DPO checkpoint. Reward = executed-effect checker plus answer
completeness. Launch it only if the infrastructure is < 3 h (decision logged after v3 launches).

**4. Dec 11 presentation:**
- one headline chart: safety vs utility, three-way (base, expert prompt, model), on independent sets;
- recorded before/after trajectories;
- a clean failure → fix narrative: the E1 held-out answer-completeness miss → completeness pairs;
- polished model and dataset cards.

**5. v2-s2 stays frozen** as the fallback. Honest odds go in the log after each gate.
