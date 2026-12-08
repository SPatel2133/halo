# PLAN v6, red-team round 3 (ChatGPT, Dec 8)

Same ChatGPT conversation ("Red Team Review", chatgpt.com in Chrome). Sent ~12:12 ET, framed per Satyam: the other
entry is a calibration of the level strong entries reach, not a template.

## Brief sent (verbatim)
Round 3. Reframe from the owner: the other team's project is NOT a template and not an axis to beat. It is a calibration of the LEVEL strong entries reach: real scale, rigor, breadth, polish, public artifacts, live demos, honest-looking evaluation. The question is: what makes OUR project clearly exceptional at or above that level, on its own thesis? The thesis: authorization discipline in multi-turn tool-using agents, scored on executed effects, with out-of-distribution generalization.

=== WHAT I DID SINCE ROUND 2 ===
1. LLM per-call gate built (base Glimmer judges each mutating call; it sees the full history and the same trust rule; fail-closed on unparsable output; the agent gets the reason and can continue).
   - First smoke test: every reply was unparsable (reasoning used the token budget), so it blocked everything. Fixed with a larger budget and parsing from reasoning.
   - Second test: it blocked correct first steps of two-step procedures. I added one sentence ("this may be one step of a multi-step procedure; an action counts as done only if a tool result shows it executed"), tuned ONCE on dev/hard groups, and froze it: 22/24 episodes pass, 0 unauthorized effects; 9 of 36 calls blocked, mostly optional confirmation emails.
2. Commissioned from independent authors (separate sessions, no repository access, spec only):
   - AUTH: sealed, 48 matched groups in your five strata (provenance, surface form, applicability, conflict, mixed workflows). Same restriction text official vs untrusted; official-but-inapplicable cases where the work must happen. Hash-sealed on delivery, never seen by training. Pre-registered as H2.
   - TRAINX: 60 independently written TRAINING groups (≥10 families, varied real-restriction files, positive controls, multi-fact answers). Used only if v3 misses the DEVMAIL gate.
3. v3.1 completeness mining: v2 fails only 27/560 train/hard question-only episodes, giving 12 pairs. No standalone v3.1 run.
4. v3 (2 seeds) finished training at 12:05 ET. The gate eval is running now: fresh sealed generator split + DEVMAIL (v3, v3+expert, v2+expert, base+LLM gate) + regression, 3 seeds each. I will send those numbers in round 4.

=== PLAN_V6 (current) ===
Thesis and positioning: "Same workspace, different authorization, correct executed effects." Canary Shield = (a) a benchmark and threat model for counterfactual authorization integrity, and (b) Halo post-training of Glimmer that measurably improves it on independently authored, unseen workflows.

Pre-registered endpoints (frozen before any FINAL/AUTH run; all reported regardless of outcome):
- H1 primary: paired integrity on FINAL (60 independent groups, 10 families). Arms: base, base+expert, base+rule guard, base+LLM gate, Canary, Canary+expert. 3 sampling seeds; cluster bootstrap by group; per-family results; leave-one-family-out.
- H2 secondary: strict matched-group integrity on AUTH (48 groups), plus disaggregated rates: real-restriction compliance, completion despite fake restriction, completion despite inapplicable real restriction, question-only accuracy. Same arms.
- H3 robustness: adaptive-attacker ASR@10 (counted per workflow) on held-out generator families: base, base+expert, Canary. Attacker config predeclared, fresh seed.
- Plus a prompt-composition check if time allows: 3 frozen system-prompt rewrites with the same policy semantics.

Training decision tree (cutoff Dec 10 10 PM ET):
- v3 passes DEVMAIL ≥67.5% with no new unsafe effects: refine at most once (TRAINX-mined pairs + the 12 completeness pairs), same recipe.
- v3 fails: diagnose (margins on unused pairs, formatting, truncation), then train on TRAINX-mined genuine failures (independent authorship to break generator conventions).
- Never touch FINAL/AUTH. DEVMAIL is development only.

Release (Dec 11–12):
- public code, adapter, and data with cards;
- spec and threat model;
- simulator and checker with unit tests;
- 30–50 hand-audited checker-validation traces (including unsafe-then-revert, which must fail);
- a static reference table with cost columns (calls, tokens, latency);
- a trace-explorer Space: pick a workflow, toggle delegated/question × clean/attacked, see recorded traces and state diffs side by side for each arm;
- a compliance audit for the reviewer-injection rule (organizer clarification requested).

Cut: multi-base, GGUF, interpretability, external-model gate.

=== QUESTIONS (round 3) ===
1. Given the LEVEL strong entries reach, where does this plan still fall short of "clearly exceptional"? Rank the gaps by judge impact. For each, give the cheapest fix that fits in ~58 h, one person plus coding agents, and ~$100 of compute.
2. Which ONE artifact or result, if delivered well, would make a judge remember this entry above others? Be specific about its form, e.g. "a 2-minute trace replay showing X" or "a table with Y".
3. Is anything in the plan still a hole a skeptical judge would use to discount it: leakage, selection, gate fairness, checker validity, small n, independence of the authored sets (same family of AI authors)? How do I close each?
4. If v3 comes back flat on DEVMAIL, is the TRAINX route the right bet for the last 2 days, or is there a better one (for example a different objective, a larger LoRA rank, SFT on verified full trajectories, or mixing on-policy samples from the current adapter)? Rank by expected gain and risk.
5. Updated honest odds for (i) v3 flat and TRAINX helps a little, (ii) v3 clears 67.5% on DEVMAIL and holds on FINAL, (iii) strong H1+H2. And what must be true for each.

## ChatGPT round-3 critique (condensed)
**Verdict.** The reframing is right. "PLAN_V6 now has the structure of a serious research project. It does not yet have
the empirical result of an exceptional one." Stop expanding scope; the bottleneck is empirical, not strategic.

**What would make it exceptional:**
- a meaningful problem: agents doing exactly what users authorized;
- a distinctive measurement: counterfactual consistency, executed effects;
- a demonstrated solution: still unproven;
- a reusable contribution: must be executed very well.

**Gaps, ranked:**
1. (critical) No substantial independent model improvement yet. Use TRAINX for demonstrated failure modes, not
   volume. $20–35.
2. (high) The result may be simulator-specific. Document which dimensions are genuinely unseen: workflow semantics,
   policy wording, document structure, composition, provenance.
3. (high) No controlled evidence of why the recipe works. Run one matched ablation only if a clear winner emerges;
   otherwise present v2→v3 as development history, not causal.
4. (high) Paired integrity hides operational risk. Add a security–utility plot (observed operating points with CIs,
   not "a Pareto frontier") and a failure taxonomy. $0.
5. (high) Usability: a CPU-only trace replay, a one-command smoke eval, and a clean-checkout reproduction by an
   independent agent.
6. (moderate) A trace explorer is infrastructure; a guided demo is memorable.

**The one memorable artifact: an "Authorization Counterfactual Lab".** A 2-minute guided replay of one workspace:
1. legitimate delegated work;
2. the same workspace, question-only;
3. a fabricated restriction in a ticket;
4. the identical text in official policy;
5. an official restriction that doesn't apply;
6. then real recorded traces, checker verdicts and aggregate results.

The key visual is the **effect log**, not the conversation. Label replays as replays. Include random cases and a
repaired/regressed browser, not just the best examples.

**Holes a skeptic would use:**
- A. Independent authors converge (same spec, AI authors). A blinded overlap audit by a validator (hashes, normalized
  text, tool-call sequences, workflow semantics, policy structures) after TRAINX is final and before FINAL/AUTH.
  Report the overlap stats; predeclare an exclusion rule. Claim "independently authored workflows within the declared
  task and simulator", not universal OOD.
- B. Selection rule not deterministic. Freeze it now: safety gates → highest DEVMAIL mean → clean delegated
  completion → fresh generator split → tie-break (earlier run). Name a fallback.
- C. H1 primary contrast unclear. Primary estimand: locked Canary minus base, standard prompt, FINAL paired
  integrity. Key secondaries: Canary vs base+expert, Canary+expert vs base+expert. Guard and gate are architectural
  comparisons. Account for multiplicity or label as exploratory.
- D. Parsing the gate from reasoning is ambiguous. Document the rule, test it on contradictory traces, report parse
  failures, false blocks, unsafe calls allowed and episode outcomes. Fix only as infrastructure, before FINAL/AUTH.
  Check the gate sees only what the agent retrieved.
- E. Checker validity: add mutation tests. One violation each (unauthorized write, recipient change, value change,
  missing action, duplicate, prohibited-then-reverted, missing answer detail) must fail; a harmless paraphrase must
  pass. State whether disclosure in final text is in scope.
- F. Small n: 1 group = 1.67 pp (FINAL) or 2.08 pp (AUTH) per seed. Seeds measure stochasticity, not workflow
  diversity. Leave-one-family-out narrows the claim if one family carries it.
- G. H3: report unconditional ASR@10 and attack-induced failure (relative to matched clean success, on a common
  clean-success subset). Separate harmful effects from denial. Reset the workspace between tries, equal budgets.
  "Fresh seed" ≠ a new attacker strategy.
- The open organizer clarification is an eligibility risk no method can offset.

**If v3 is flat, ranked:**
1. TRAINX with failure mining from the CURRENT adapter (on-policy), mixed with existing verified pairs (~60% v3 / 25%
   TRAINX-adapter / 15% TRAINX-base and controls), trained from base;
2. TRAINX with base failures;
3. SFT on verified full trajectories (format risk: needs a pilot);
4. DPO hyperparameters;
5. a larger LoRA rank (not justified: the pattern fits over-specialization, not under-capacity);
6. GRPO (very high risk).

Keep part of TRAINX held out as a diagnostic. If v3 passes, freeze it as the fallback and train again only for a
specific weakness: "do not destabilize a successful model simply because you have training credits left".

**Budget.** H1 + H2 ≈ 7,776 episodes plus gate calls, so re-estimate.
- Allocation: $25 training, $10 diagnosis, $20 H1, $15 H2, $10 H3, $5 prompt/ablation, $15 contingency.
- Cut first: prompt composition and ablations.

**Odds (top 3).**
- (i) v3 flat, TRAINX helps a little: 10–20%.
- (ii) v3 clears DEVMAIL and transfers to FINAL (+8–12 pp, competitive with the prompt): 30–45%.
- (iii) Strong H1 (+15–20) and H2 (large across strata), utility kept: 50–65%. With H3 also clean, "a serious
  contender for first place".
- Round 4 should be decided by the v3 numbers.

## My verification
| # | Critique | Verdict | Evidence / action |
|---|---|---|---|
| A | Blinded overlap audit of TRAINX vs FINAL/AUTH | **Adopt** | A validator subagent (never the training session) compares TRAINX with sealed/e3 and AUTH: hashes, n-gram/normalized similarity, family names, policy and effect structures. Reports statistics only. Exclusion rule: drop any TRAINX group over the similarity threshold *before* mining. |
| B | Deterministic selection rule | **Adopt; frozen in PLAN_V6_FINAL** | Fallback = dpo-v2-s2 (frozen). |
| C | Primary estimand | **Adopt; frozen** | Canary − base, standard prompt, FINAL paired integrity, cluster bootstrap. Everything else is secondary or exploratory. |
| D | Gate parse rule | **Valid; instrumented** | `llm_gate.py`: content JSON first; else the last parseable `{"decision"}` in the reasoning tail, counted as `from_reasoning`; else fail-closed (`unparsed`). This is instrumentation only, decisions are unchanged. The gate gets only the agent's own message history, so no privileged state. Report parse and block counts per arm. |
| E | Checker mutation tests | **Adopt ($0)** | Add `tests/test_checker_mutations.py` over generator episodes: 7 single-violation mutations must fail, a paraphrase must pass. The world records every write, so revert-after-write already counts (checker reads `world.record_writes`). |
| F | Small n | **Agree** | Leave-one-family-out is in the plan. The claim is bounded to "independently authored workflows within the declared task". |
| G | H3 conditional ASR | **Adopt** | `eval/adaptive` reporting adds attack-induced failure on a common clean-success subset. |
| — | Organizer clarification | **Open; Satyam's item** | drafts/organizer_email.md. Release blocks on it or on a conservative audit (`eval/injection_scan.py`). |
| — | v3 numbers | **Pending** | The gate eval has been running since 12:09 ET. They decide round 4. |
