# Canary Shield: status (Dec 8, 17:35 ET)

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

## Running now
- **v3.y** (plain DPO, 2 seeds, HF): jobs 6b18834a, 6b18834d. Same recipe, more TRAINX weight (230/400 rows,
  37 unique attack pairs).
  - The eval watcher scores them automatically when done: DEVMAIL ×3, +expert ×3, regression, gate s0.
  - Scoring runs on 70-min self-stopping Modal servers, so nothing idles if the laptop disconnects.
- **Selection** stays the frozen rule over all candidates. The bar is not lowered.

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
- None right now. If v3.y also misses 0.675, the choice for the FINAL run is the frozen fallback (v2-s2), as
  pre-registered.
  - v3x/v3.y would be reported as the secondary "Canary+expert vs base+expert" result and as development evidence.
  - If you want the bar or the H1 candidate changed, that has to be a logged protocol amendment BEFORE FINAL is
    opened.

## Earlier today
- Blind sealed; v3 failed promotion; ChatGPT round 4.
- TRAINX defect found and repaired (18/60 groups unsolvable).
- Devin is T4-only and Baseten has no GPU credit.
- Several infra bugs fixed: vLLM key starting with "-", serve/wait leaving servers idle, stalled downloads.

## Odds (subjective)
- Slightly up from this morning: there is now a real, consistent training gain on independent data.
- Roughly 15–25% top-3 as things stand.
- Higher only if v3.y crosses the bar, or the Canary+expert gain holds and is significant on FINAL.
