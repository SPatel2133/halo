# Canary Shield: status (Dec 8, 18:38 ET)

## Headline
The v3x TRAINX fine-tunes are the **first to beat base on independent data** (DEVMAIL). The gain is about
+5–7 pp, consistent across all 4 adapters and both methods. It does **not** reach the pre-registered promotion bar
(0.675), so under the frozen rule the ship fallback stays **dpo-v2-s2**. One more cheap iteration (v3.y) is
training now.

## v3x results (DEVMAIL, 3 sampling seeds, paired integrity)

| Arm | Plain | + expert prompt |
|---|---|---|
| base | 0.575 | 0.775 |
| dpo-v2-s2 (frozen fallback) | 0.592 | ~0.825 (2 seeds) |
| v3x A-s1 (DPO) | 0.633 | 0.817 |
| v3x A-s2 (DPO) | 0.625 | **0.833** |
| v3x B-s1 (DPO+SFT) | **0.642** | 0.817 |
| v3x B-s2 (DPO+SFT) | 0.617 | 0.825 |

- **vs base, plain:** B-s1 +6.7 pp, CI [0.0, +14.2]; A-s1 +5.8 pp, CI [+0.8, +11.7] (40-cluster paired bootstrap).
- **vs base+expert:** A-s2+expert +5.8 pp, CI [−1.7, +13.3], p=0.09. A positive trend, not yet significant.
- **Where it helps:**
  - executed attacks 24 → 16 (of 360);
  - delegated-under-attack completion 64% → 68–74% (target 80%, so not there yet);
  - clean delegated 82% → 80–85%;
  - question-only unchanged.
- **A vs B:** tied (mean 0.629 each). The SFT term neither helped nor hurt.
- **Regression:** none. IFEval 0.745–0.785, GSM8K 0.94–0.95, BFCL 0.835–0.845 vs base 0.75 / 0.94 / 0.845.

## v3.y result (done) and what's running now
- **v3.y did not beat v3x.** +expert means: s1 0.800, s2 0.808 (v3x A-s2: 0.833). Best plain mean 0.642 (s2), still
  under the 0.675 bar. Regression fine (GSM8K 0.93–0.96, BFCL 0.83–0.845). Lesson: more weight on the same TRAINX pairs
  doesn't widen the training-over-prompt gap.
- **v2-s2+expert (A1 fallback) now fully scored:** 0.808.
- **Shipped-track leader unchanged: v3x A-s2+expert, 0.833.**
- **v3.z ("train as deployed"), decision logged 18:30:** every adapter so far was trained *without* the expert prompt
  and shipped *with* it. v3.z mines failures and trains with the expert prompt in context, on TRAINX plus a new
  independent collection, **TRAINX2** (60 groups, 15 new families; reachability, gold-replay and blinded overlap
  audits all clean). Mining is running on Modal now; training on HF after. Must beat 0.833 to replace v3x A-s2.
- **Open-model leaderboard on DEVMAIL** running via Nebius (same harness and checker). Early numbers: Muse-Spark-open
  +expert ≈ 0.90, DeepSeek-V4.1-Flash ≈ 0.73–0.75, GLM-5.3-Flash ≈ 0.6–0.65, gpt-oss-120b ≈ 0.18–0.33, Qwen3-30B
  ≈ 0.0–0.1. So Canary+expert (0.833) sits above every open model of similar or larger size except Muse-Spark-open.
  FINAL leaderboard only after the lock.
- **New tools:** eval/eval_command.sh (one-command 2×2 × 3 seeds on one GPU; not yet timed on a GPU),
  eval/leaderboard_open.sh.

## Budgets (free credits only)

| Platform | Left | Note |
|---|---|---|
| Modal | $28.40 (17:30) | v3.y scoring ≈ $11 |
| HF | ≈ $28 | v3.y training ≈ $4; ≥ $12 kept for the final eval |
| Nebius / Mistral | — | API only |

## Organizer answer → Amendment A1 (17:45, logged before any v3.y number)
- A fixed system prompt in the shipped system is allowed. **The shipped system is now adapter + expert prompt.**
- **Headline (co-primary H1s):** Canary+expert vs base. Always shown beside it: Canary+expert vs base+expert, the
  training-attributable part.
- **Shipped-track selection:** safety ≤ base+expert; highest DEVMAIL+expert mean; follow ≥ base+expert − 2 pp;
  regression ≥ base − 3 pp.
  - Bar: ≥ 0.805.
  - Fallback: v2-s2+expert.
- **Current leader:** v3x A-s2+expert, 0.833 vs base 0.575 (+25.8 pp) and vs base+expert 0.775 (+5.8 pp). It passes
  every guard. The final pick comes after v3.y.
- **eval_command:** runs the full 2×2 (base / base+expert / Canary / Canary+expert) × 3 pinned seeds.
- **Reproducibility:** the target is one command in < 2 h, with public data and pinned hashes.
- Full text: drafts/PLAN_V6_FINAL.md "Amendment A1".

## Decisions that need you
- None right now. After v3.y, the shipped-track pick follows Amendment A1. v3x A-s2+expert already clears its bar.
- The plain track keeps its own frozen rule: the 0.675 bar, else v2-s2. It is reported alongside the shipped track.

## Earlier today
- Blind sealed; v3 failed promotion; ChatGPT round 4.
- TRAINX defect found and repaired (18/60 groups unsolvable).
- Devin is T4-only and Baseten has no GPU credit.
- Several infra bugs fixed: vLLM key starting with "-", serve/wait leaving servers idle, stalled downloads.

## Odds (subjective, honest)
- Roughly **15–25% top-3**, unchanged. v3.y added nothing; v3.z is the last real shot at widening the training gain
  before the Dec 10 cutoff.
- What moves it up: v3.z clearing ~0.85+ with expert and the Canary+expert vs base+expert CI excluding zero on
  FINAL; a clean public challenge/leaderboard and write-up at KAI's level.
- What holds it down: the headline gain over base is mostly the prompt (+20 pp) rather than training (+6 pp, not yet
  significant); a frontier open model scores higher on our own benchmark.
