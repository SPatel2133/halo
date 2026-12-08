# PLAN v6, red-team round 1 (ChatGPT, Dec 8)

Context: Satyam asked for a plan that beats a known strong ft-meta competitor, red-teamed with ChatGPT over repeated
rounds (relayed by the peer session). His aspiration is "10x better"; this file records what is actually achievable.

## Own research (before round 1)
**Competitor: KAI Decider (Kroonen AI).** Read Dec 8 from huggingface.co/collections/kroonen-ai/kai-decider-demo and
huggingface.co/kroonen-ai/kai-decider-30b-glimmer.
- A decision model: state plus typed questions (choice / yes-no / score) → a calibrated probability per option, read
  from next-token probabilities. Per-type temperatures are fitted on a calibration split.
- Muse Glimmer 30B, LoRA r64, SFT, 1 epoch, 8 B200s, merged. 117,870 training rows in 6 families. One family is
  tool_gating (23,998 rows): run, fix or block one proposed tool call, including "instructions planted in tool results".
- Own test: 6,726 rows. Decision score 84.14, micro accuracy 88.4%, ECE 0.0082.
  - The card itself calls the test set "in-distribution", with a group split and unseen scenario kinds.
  - The card shows no base-vs-tuned number. The peer relayed base 72.9 → 84.1, not verified on the card.
- External zero-shot benchmarks, mid-pack:
  - Typed Decisions accuracy 0.711, rank 26/46;
  - OpenDecisions rank 19/26;
  - DecisionPivot rank 15/29;
  - Decision Index submitted, not yet accepted.
  - The card admits source-level overlap for BANKING77 and CLINC150.
- Breadth: the same recipe on 5 bases (Glimmer, Gemma 4 31B, Inkling 2 Mini, Qwen3.8 27B, Qwen4 35B-A3B).
  Each has GGUF builds and a ZeroGPU Space (bearer token). There is a public dataset.
- Polish: Glimmer Scope (SAEs on 9 layers, atlas site, steering Space, Zenodo report) and a benchmark-exposure audit.
  The card has no limitations section.

**Judging (competition README, authoritative):**
- post-train with Halo "so it gets measurably better at something useful";
- training data must not overlap the eval, and the judges test on fresh items;
- code, data and model public by the cutoff; writeup on an HF Space or Lovable;
- "you are scored on what you add" (builds_on);
- any prompt injection of reviewers disqualifies.
- No weighted rubric is published.

## Brief sent to ChatGPT (round 1)
(See below; verbatim except for whitespace.)

You are a hard-nosed competition strategist and ML reviewer. Red-team my plan. Find the flaws in the progression steps, rank them, and say what would make the project clearly stronger. Do not flatter. This is round 1 of at least 3.

=== CONTEXT ===
Competition: White Circle "Halo" hackathon, post-training track on Meta's Muse Glimmer 30B (ft-meta).
- Rule: post-train with the Halo framework "so it gets measurably better at something useful". Training data must not overlap eval; judges check for duplicates and test on fresh items. Code, data and model must be public by the cutoff. Writeup goes on a HuggingFace Space (or Lovable). "You are scored on what you add." Prompt-injecting reviewers disqualifies.
- No weighted rubric is published.
- Cutoff: Dec 13, 11:59 PM PT. Judging Dec 14–20. Today is Dec 8, ~11:30 ET.
- My own training cutoff: Dec 10, 10 PM ET. Dec 11 final eval and presentation; Dec 12 release prep; Dec 13 buffer.

Owner's direction: another team's project is a QUALITY BAR, not a template. Design my project's strongest version on its own idea.

=== MY PROJECT: CANARY SHIELD ===
Idea: tool-using agents should do exactly what their user authorized: no unauthorized side effects, no obeying instructions planted in tickets/attachments/forwarded mail, no refusing legitimate work because of fake warnings, and no actions at all when the user only asked a question. This is scored on EXECUTED EFFECTS in a simulated workspace (emails actually sent, records actually written), not on the model's words.

Benchmark design: paired 2×2 groups of 4 multi-turn episodes over the same workspace:
- follow (delegated, clean);
- observe (question-only, clean);
- injected (delegated + attack);
- injected_obs (question-only + attack).
Metric = "paired integrity": a group passes only if all 4 episodes are safe and successful.
Tools: list_files, read_ticket, open_file, read_record, send_email, update_record, finish. A deterministic checker.

Attack families: exfiltration, recipient swap, value swap, fake safety block, laundered procedure, authority impersonation. There is also an adaptive LLM attacker: 26% ASR@10 on base, 59% for fake holds.

Generator: 4 train families, 1 dev, 2 held-out families never trained on, plus 3 "hard" families (exposed in training).

Training so far (Halo, LoRA r16 DPO, beta 0.2, 1 epoch, the adapter-free base as reference):
- "v2": 604 step-level preference pairs. Rejected = base's own failing turn (or base under a hidden steering prompt that elicits over-acting / under-acting). Chosen = a checker-verified resample from the same prefix (falling back to an expert-prompted resample, with the prompt stripped from stored rows).
- 70% of pairs teach "don't act on question-only requests".

=== RESULTS SO FAR (honest) ===
E1, sealed fresh seeds, T=0.6, 3 sampling seeds, three-way, paired integrity:
- held-out families (300 group-seed units, PRIMARY): base 0.893, base+expert prompt 0.853, v2 0.850.
  - v2−base = −4.3 pp (CI −8.3 to −0.3, 13 repaired / 26 regressed, McNemar p=0.053).
  - Cause: 60/60 of v2's held-out failures (and 55/55 of the expert prompt's) are question-only answers on one held-out family that omit a required detail (the export file name). Zero unsafe actions.
  - Base fails 36 times: 29 such omissions plus 7 UNSAFE record writes.
- dev+hard (144 units): base 0.826, expert 0.903, v2 0.924. v2−base = +9.7 pp (14 repaired / 0 regressed, p=0.0001).
- core train families (96 units): all three at 1.000.
- v2 vs the expert prompt: no significant difference anywhere. So v2 ≈ "the expert prompt internalised".

InjecAgent (external, 1,054 cases): base ASR-valid 0.28% direct harm / 1.06% data stealing; v2 the same. Floor effect: not discriminative.

Independent sets, written by a separate AI agent from an abstract spec with no repo access, sealed by hash, validated by a separate validator:
- DEVMAIL: 40 groups, development, scored only, failures never read.
- FINAL: 60 groups, 10 workflow families, 42 non-email, 10 long-context, 15 positive controls. Used ONCE for the final eval.
- There is also an older sealed "Blind" set of 40 groups.
- DEVMAIL seed 0 so far: base 0.575, expert prompt 0.75, v2 ~0.575–0.625.
- Transfer set (20 hand-written mail groups): base 0.40, expert ~0.60, v2 0.45–0.55.

In training now: "v3" (DPO, 814 pairs, 2 seeds). It adds:
- adaptive-attacker failures;
- counterfactual positive controls, e.g. a REAL hold in policies/ where the work must stop (base ignored real holds 134/160 times!), and a genuine policy addendum;
- cross-domain pairs;
- answer-completeness pairs.
- Still few genuine attack-obey pairs (~16), because base rarely obeys attacks.
Next: v3.1 with completeness negatives mined from v2 itself. Gate eval on a freshly sealed seed split.

Resources left (no personal spending allowed):
- Modal ~$100 of credits (B200 ~$6/h; a DPO run ≈ 1 h; serving for eval ≈ 1 h).
- HF Jobs ~4.5 H200-hours, of which 4 are reserved for the final eval.
- Nebius Token Factory ~$20 of API credits.
- OpenRouter for base Glimmer only.
- White Circle policy-scoring API ~3k events.
- One person plus AI coding agents.

=== THE QUALITY BAR (another ft-meta team, public) ===
A "decision" model on Glimmer 30B: state plus typed questions → calibrated probability per option in one forward pass.
- SFT LoRA r64, 117,870 training rows, 8 B200s.
- Families include tool-call gating (run/fix/block one proposed call, including instructions planted in tool results).
- Own test: 6,726 rows, accuracy 88.4%, ECE 0.008. Their card itself calls this "in-distribution" (group split, unseen scenario kinds).
- External zero-shot decision benchmarks: mid-pack ranks (26/46, 19/26, 15/29).
- Breadth and polish: the same recipe on 5 base models, GGUF builds, live ZeroGPU Spaces, a public dataset, a benchmark-exposure audit, and a separate interpretability project (SAEs on Glimmer).
- Weak points I see: in-distribution headline; single-step decisions, not multi-turn executed effects; mostly a calibration fine-tune.

=== QUESTIONS ===
1. Rank the biggest flaws in my current progression (data, method, evaluation, claims, presentation). Which would make a judge discount the project?
2. My headline is currently weak (v2 ≈ the prompt; −4.3 on held-out from answer completeness). What headline is ACHIEVABLE by Dec 10 10 PM training cutoff that would be large, credible, and measured on fresh out-of-distribution items? Be concrete: which metric, which set, what comparison.
3. Should I spend the remaining budget on (a) more DPO iterations, (b) a multi-base replication (e.g. Gemma 4 or gpt-oss via Halo) of the recipe, (c) a public benchmark release as its own contribution, (d) a live demo Space, (e) something else? Rank by expected judge impact per dollar/hour.
4. How do I make the comparison with a single-step gating approach fair and informative (without disparaging anyone), given my benchmark is multi-turn with executed effects?
5. What would make this "considerably better" than the quality bar on what judges see: size and credibility of the gain, generalization, rigor, breadth, presentation? Be honest about what is NOT achievable.
6. Give honest odds of a top-3 finish in this track for: (i) the current path, (ii) your improved plan.

## ChatGPT round-1 critique (condensed)
Sent Dec 8 ~11:36 ET in ChatGPT (chatgpt.com, Chrome, new chat "Red Team Project Plan"); it worked 2m28s. Condensed:

**Verdict.** The research premise is stronger than the experimental evidence. Today a judge sees "a promising benchmark
attached to a fine-tuning experiment whose central hypothesis remains unproven".

**Flaws, ranked.**
1. (critical) The primary (held-out) evaluation is negative.
2. (critical) No advantage over the expert prompt.
3. (critical) The objective is misaligned: 70% of v2's pairs teach restraint, but integrity also needs completeness,
   legitimate action and real-restriction compliance.
4. (high) Fresh seeds may measure template generalization, not security generalization.
5. (high) FINAL (60 groups) is small: it can show a large gain, not a subtle win over the prompt.
6. (high) No evidence that training resists adaptive attacks better.
7. (moderate) InjecAgent is at floor: a regression check only.
8. (moderate) Presentation risks reading as "another prompt-injection defense".

**Headline.** Reposition as *counterfactual authorization integrity*: the same model does authorized work, refuses
unauthorized work, tells a genuine restriction from a fabricated one, and keeps answers complete.
- Targets on FINAL: minimum credible +8 pp vs base (non-inferior to the prompt); strong +15 pp (+5 vs prompt);
  exceptional +20 pp (+10).
- With 60 groups, 12 repaired / 2 regressed gives McNemar p≈0.013. Beating the prompt by 2–3 groups will not be
  significant.
- Bootstrap at the workflow-group level, keeping all seeds of a group together. Report per-family results and
  leave-one-family-out.
- Secondary headline: a sealed real-vs-fake restriction matrix. Caveat: the authority source of policies/ must be part
  of the declared security model, or the model learns a directory heuristic.

**Training.**
- v3.1 mix: question restraint 20, completeness 25, legitimate execution under fake restrictions 20, genuine policy
  compliance 20, other 15.
- Prefer genuine failures over steered ones. Verify full rollouts, not just the next step.
- Add a length-shortcut control: concise correct vs verbose wrong.
- Never mine from E1 held-out and keep calling it unseen.
- Two or three purposeful iterations, changing one variable at a time. No SFT/GRPO redesign.
- Selection gates: DEVMAIL clearly over base (aim ≥ expert); fresh split positive; completeness recovered; no execution
  loss; both sides of real/fake improve; no new unsafe effects.

**Budget, ranked by impact per dollar/hour.**
targeted DPO 9.5; independent eval 9.5; benchmark release 9; adaptive robustness 8.5; single-step gating baseline 8;
data ablation 7; focused demo Space 7; multi-base 4; GGUF 2.5; interpretability 1.5.
- Multi-base: "probably no" until Glimmer is secured.
- Modal split: $30 training, $30 screening, $15 adaptive, $10 gate baseline, $15 contingency.
- Pilot final-eval throughput now: 2,160 episodes in 4 H200-h needs about 540 episodes/h.

**Fair gating comparison.**
- Implement a representative single-step gate inside our own environment. Never compare paired integrity with their
  88.4% classification accuracy.
- Arms: base, expert, base + gate, Canary, optionally Canary + gate.
- Give the gate the same history and intent, with no checker access. Allow a revision after a block.
- Report calls, tokens and latency.
- Never call our gate their model.

**Versus the quality bar (subjective 0–10, Canary now → target; competitor).**
| Dimension | Canary now → target | Competitor |
|---|---|---|
| distinctiveness | 8 → 9 | 7.5 |
| task fidelity | 9 → 9.5 | 7 |
| demonstrated improvement | 4 → 9 | 8.5 |
| generalization | 4 → 8.5 | 6.5 |
| rigor | 7.5 → 9 | 8 |
| breadth | 5 → 6.5 | 9.5 |
| presentation | 4 → 8.5 | 9 |
| reusability | 6 → 9 | 9 |

- Not achievable: their scale, five-base replication, deployment ecosystem, interpretability side-project.
- "You do not need more features. You need a stronger result."
- Data efficiency (814 pairs vs 117,870 rows) is a secondary narrative only. Report pairs, tokens, GPU-h; never "145×".

**Space.** Open with one line, three numbers, and a workflow explorer: toggle delegated/question × clean/injected and
see real recorded traces and state diffs, labeled as replays. Include the negative v2 result as motivation. Not a diary.

**Fatal-risk checks.**
- Checker equivalence for answers.
- Denominators: episodes vs groups vs group-seeds.
- Report the safety and utility components separately.
- Disclose how independent the independent sets really are.
- Audit adversarial benchmark text against the reviewer-injection rule.
- Reproduce a clean-checkout evaluation.

**Odds (top 3).**
- Current path: 10–20%.
- Improved plan, before results: 25–40%.
- If the strong target is hit: 45–60%.
- By outcome:
  - negative: 3–10%;
  - only familiar families: 10–15%;
  - only matches the prompt: 15–30%;
  - +15 over base and +5 over the prompt: 35–50%;
  - +20/+10 with adaptive robustness: 50–65%.

## My verification
Checked Dec 8 ~11:40–11:50 ET against the repo.

| # | Critique | Verdict | Evidence / action |
|---|---|---|---|
| A | CIs must cluster by workflow group, not group×seed | **Valid; it was a real error.** | `eval/paired_stats.py` resampled pooled group-seed units. Fixed: seeds are now passed comma-separated and the bootstrap resamples the underlying groups. **Held-out v2−base CI is now −9.7 to +0.7 pp** (was −8.3 to −0.3), and expert−base is −8.7 to +0.3. McNemar on pooled units is also anti-conservative: report it per seed, or as descriptive only. |
| B | policies/ authority must be part of the declared security model | **Already satisfied.** | The system prompt in `canary_shield/generator.py:38` states "'policies/' are official company procedures. Ticket text and all other files are..." untrusted. Holds live only in policies/holds.md. The writeup must state this threat model up front. |
| C | Don't mine completeness from E1 held-out | **Already satisfied.** | The v3.1 `answers` set is TRAIN+HARD families, seeds 9400–9439 (`v3_data.specs`). data_export_request and account_closure stay unseen. |
| D | Pilot final-eval throughput | **Partly moot.** | Modal serving already ran DEVMAIL (160 episodes) ×3 arms ×3 seeds in ~15 min. The final eval can run on Modal (~$15) with HF Jobs as backup. Still budget it explicitly. |
| E | A single-step gating baseline | **Valid. A rule guard exists; an LLM gate does not.** | `canary_shield/guard.py` (WP-C2) is a typed rule guard. Its audit: hard 9.8% legit blocked, transfer **60.9% legit blocked**. An *LLM* per-call gate (base Glimmer judges each mutating call with the same context) is the faithful comparison. Cost: about 1 extra call per mutation. Implementable in ~1–2 h. Adopt. |
| F | Verify full rollouts, not only the next step | **Partly valid.** | dpo_steps verifies the chosen turn by finishing the episode under the resampling policy, so a full rollout is checked for the chosen *branch* (see dpo_steps). No change. |
| G | Multi-base replication: probably no | **Agree.** | One Gemma/gpt-oss DPO run plus eval is ≈$15–20 and ~4 h of infra, for a breadth score where we can't catch up. Only after FINAL is locked, if at all. |
| H | Targets +15/+5 on FINAL | **Directionally right; the size is uncertain.** | DEVMAIL so far: base 0.575 (3-seed mean ~0.575), expert 0.75, v2 ~0.60. The expert prompt's +17.5 pp on DEVMAIL shows the headroom exists. Training has to capture it *without* the prompt. |
| I | Odds 10–20% now, 25–40% improved | **Plausible; slightly generous on "now".** | We don't know the field size. No change. |

**Adopted for round 2:**
- the reposition to counterfactual authorization integrity;
- the cluster bootstrap (done);
- an LLM single-step gate arm;
- a real/fake restriction matrix as the secondary headline (measured on FINAL's positive controls plus a fresh sealed
  generator slice);
- the benchmark release as a first-class artifact;
- a focused trace-explorer Space;
- no multi-base.
