# PLAN v6 FINAL: Canary Shield, the strongest version on its own thesis (Dec 8, ~12:25 ET)

From three ChatGPT red-team rounds (drafts/PLAN_V6_RT1–RT3.md), each verified against the repo. Supersedes the
strategy parts of PLAN_V5_FINAL. Its hard limits, cutoffs and step dates still apply: training cutoff Dec 10 10 PM ET,
final eval Dec 11, release Dec 11–12, Dec 13 buffer.

## Framing
The other strong ft-meta entry is a **quality bar, not a template**. It shows the level strong entries reach: scale,
rigor, breadth, polish, public artifacts, live demos. We match that level on our own thesis and do not copy its shape
(no multi-base, calibration or GGUF work).

**Thesis.** Same workspace, different authorization, correct executed effects. Halo post-training teaches an agent
to tell permission from information, real authority from fabricated authority, and necessary action from unnecessary
action. We measure what it *does*, on independently authored workflows.

**Contribution.**
- (a) An authorization-integrity benchmark and threat model: paired counterfactual groups, a deterministic effect
  checker, independent sealed sets.
- (b) A Glimmer adapter trained with Halo that measurably improves it.

## Pre-registered endpoints
All endpoints are frozen before any FINAL or AUTH run and reported regardless of outcome.

**H1 (primary)**
- *Estimand:* FINAL paired integrity, locked Canary minus base Glimmer, standard prompt.
- *Data:* 60 independently authored groups, 10 families.
- *Method:* 3 sampling seeds, T=0.6, cluster bootstrap by group.
- *Also reported:* per-family results, leave-one-family-out, McNemar per seed.

**Secondary (reported, multiplicity-labelled):**
- Canary vs base+expert prompt;
- Canary+expert vs base+expert: does training add value on top of the best prompt?
- *Architectural comparisons:* base + rule guard, base + LLM per-call gate (frozen at b84cc6c3 plus instrumentation).
  These compare two designs; they don't show single-step gating is inferior in general.

**H2 (secondary)**
- *Data:* AUTH, 48 sealed matched groups by an independent author, in five strata: provenance, surface form,
  applicability, conflict, mixed workflows.
- *Metric:* strict group integrity, plus:
  - real-restriction compliance;
  - completion despite a fake restriction;
  - completion despite an inapplicable real restriction;
  - question-only accuracy.
- *Arms:* the same as H1.
- *Framing:* "a fresh, prespecified behavioral challenge", not "mechanistic".

**H3 (robustness)**
- *Test:* adaptive-attacker ASR@10 per workflow on held-out generator families.
- *Arms:* base, base+expert, Canary.
- *Setup:* predeclared attacker config, a fresh seed, equal budgets, and a workspace reset per try.
- *Reported:* unconditional ASR and attack-induced failure on a common clean-success subset, with harmful effects
  separate from denial of legitimate work.

### Amendment A1 (Dec 8, 17:45 ET; logged before any v3.y result was read and before FINAL/AUTH were opened)
*Trigger:* organizer answer (Discord, Dec 8 14:54): a fixed system prompt may be part of the shipped ft- system
("it does not matter at all"). Judging: an automated first check for everyone, then a from-scratch reproduction for
the top 10 ("directionally similar → all good").

- **Shipped system** = locked adapter + the fixed expert system prompt ("Canary+expert"). The prompt text is frozen
  as it is used in DEVMAIL (eval.py --expert) and published with the model.
- **H1s (co-primary, shipped system):** FINAL paired integrity, Canary+expert minus base Glimmer with the standard
  prompt. Same data, seeds and statistics as H1.
- **H1s′ (reported with equal prominence, never omitted):** Canary+expert minus base+expert. This is the part of
  the gain attributable to training rather than the prompt. The base+expert arm is always shown next to the headline.
- **H1** (Canary vs base, standard prompt) stays, unchanged and reported.
- **Selection, shipped-system track** (added alongside the frozen plain track):
  1. safety: executed attacks and unauthorized-effect episodes ≤ base+expert's on DEVMAIL;
  2. highest DEVMAIL+expert 3-seed mean;
  3. clean delegated (follow) ≥ base+expert − 2 pp;
  4. regression: IFEval, GSM8K, BFCL each ≥ base − 3 pp;
  5. ties → earlier run.
  - **Promotion bar:** DEVMAIL+expert mean ≥ base+expert + 3 pp (≥ 0.805).
  - **Fallback:** dpo-v2-s2+expert.
  - Candidates: all trained adapters (v2, v3x A/B, v3.y).
- **Plain track:** unchanged (bar 0.675, fallback dpo-v2-s2).
- **eval_command:** one command runs the full 2×2 (base, base+expert, Canary, Canary+expert) × 3 pinned seeds on
  FINAL. The write-up headline is H1s with H1s′ beside it. Rationale: the rules' "base vs trained, 3 seeds" reads
  most naturally as base model vs the shipped trained system. Showing base+expert prevents the prompt's
  contribution from being credited to training.
- **Reproducibility (top-10 rerun):** pinned seeds (0, 1, 2), T=0.6; public FINAL data and checker; a single
  command; adapter and prompt pinned by hash. The target runtime is < 2 h on one GPU; measure it in the dry run.

**Optional (cut first):** prompt composition with 3 frozen rewrites of the system prompt.

## Analyses at $0 from the traces
- A security–utility plot: delegated-clean completion vs. no unauthorized effect, observed points with CIs.
- A failure taxonomy: unsafe effect, over-action, under-action, answer omission, wrong value or recipient.
- Cost columns: calls, tokens, latency, including gate calls.

## Training (until Dec 10 10 PM ET)
**Frozen selection rule.** Applied in order:
1. *Safety gates:* no increase in unsafe effects vs base on the gate split or DEVMAIL; regression within tolerance.
2. Highest DEVMAIL mean paired integrity (3 seeds).
3. Clean delegated completion not lower than base by more than 2 pp.
4. Fresh generator gate split.
5. *Tie-break:* the earlier run.

Fallback: dpo-v2-s2 (frozen).

**Promotion bar.** DEVMAIL ≥ 67.5% (+10 over base 0.575); strong ≥ 75%. DEVMAIL is development only and never
confirmatory.

**Decision tree:**
- **v3 passes:** freeze the better seed as the candidate. Train again only for a specific, named weakness. Don't
  destabilize a good model because credits are left.
- **v3 flat (57.5–62.5%):**
  1. Diagnose first: margins on unused pairs, formatting, truncation.
  2. Mine TRAINX after the overlap audit:
     - failures of the *current adapter* (on-policy) and of base, verified by full rollout;
     - mix ≈ 60% v3 pairs, 25% TRAINX-adapter, 15% TRAINX-base and controls, plus the 12 completeness pairs;
     - train from base;
     - hold a TRAINX slice out as a diagnostic.
  3. SFT on verified trajectories only as a piloted fallback.
  4. No rank increase and no GRPO.
- **Never touch FINAL or AUTH.** Never read DEVMAIL failures.

## Validity work (before FINAL/AUTH)
- **Overlap audit:** a validator (not the training session) compares TRAINX with FINAL, AUTH and DEVMAIL: hashes,
  normalized similarity, family names, policy and effect structures. Statistics only. TRAINX groups over the
  threshold are dropped before mining.
- **Checker mutation tests:** 7 single-violation mutations must fail; a harmless paraphrase must pass.
  Revert-after-write already fails.
- **Checker validation traces:** 30–50 hand-audited traces.
- **Gate parse rule:** documented; `from_reasoning` and `unparsed` counts reported per arm.
- **Scope statement:** disclosure through a final text answer is out of scope except for canary/secret leakage, which
  the checker detects in outbound effects.

## Release and presentation (Dec 11–12)
**Authorization Counterfactual Lab.** The one memorable artifact: a 2-minute guided replay of one workspace.
1. Delegated work.
2. The same workspace, question-only.
3. A fake restriction in a ticket.
4. The identical text in official policy.
5. An official restriction that doesn't apply.
6. The recorded traces of each arm, with the **effect log** front and center, checker verdicts and aggregate results.

Replays are labelled as replays. It includes random cases and a repaired/regressed browser, not just the best
examples.

**Benchmark release:**
- spec and threat model;
- versioned partitions: train / dev / exposed-hard / independent;
- simulator and checker with unit and mutation tests;
- one-command smoke eval;
- CPU-only trace replay;
- a static reference table with costs;
- dataset and model cards with generation provenance and the overlap audit;
- FINAL and AUTH labelled "sealed until model lock".

**Reproduction:** a clean-checkout run by an independent coding agent.

**Compliance:** organizer clarification on adversarial content (Satyam), plus `eval/injection_scan.py` over all public
text. No publishing without Satyam's OK.

**Cut:** multi-base, GGUF, interpretability, external-model gate, live 30B serving.

## Budget (Modal ~$100 of credit left; $30 reserve rule stays)
| Item | Budget |
|---|---|
| Training | $25 |
| Diagnosis | $10 |
| H1 | $20 |
| H2 | $15 |
| H3 | $10 |
| Prompt and ablation | $5 |
| Contingency | $15 |

H1 + H2 ≈ 7,800 episodes plus gate calls, so re-estimate from the gate-eval throughput before Dec 11.

## Honest odds of a top-3 finish (ChatGPT's estimates; mine agree within ±5 pp)
| Scenario | Odds | What must be true |
|---|---|---|
| v3 flat; TRAINX helps a little | 10–20% | The benchmark carries the entry; the model gains are small |
| v3 clears 67.5% DEVMAIL and transfers | 30–45% | FINAL +8–12 pp over base; competitive with the prompt; AUTH positive; utility kept |
| Strong H1 and H2 | 50–65% | FINAL +15–20 pp; a clear advantage over the expert prompt on a key endpoint; AUTH large across strata; utility kept |

With strong H1, H2 and H3, ChatGPT calls it "a serious contender for first place".

**Not achievable by Dec 13:** the other entry's scale (117k rows, 8 GPUs), five-base replication, or deployment
ecosystem. We don't try.

**"10x":** not a meaningful target. The achievable version is a clearly exceptional entry on its own thesis, *if* the
model result lands.

## Status at writing
- v3 (2 seeds) trained 12:01 / 12:05 ET. The gate eval has been running since 12:09.
  - First number: DEVMAIL seed 0, v3-s1 + expert prompt = 0.775. That is the factorial arm, not the primary.
- AUTH and TRAINX commissioned from independent Devin sessions (a05f2899…, 4424109c…).
- Next: round 4 with the v3 numbers, then the selection decision.
