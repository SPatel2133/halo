# Canary Shield: status (Dec 8, 15:50 ET)

## Running now (self-terminating, nothing needs this laptop)
- 4 HF training jobs (H200, timeout 3 h each). At 15:44 all were at step 20/23 (~42 s/step), so they should be done
  by ~15:50.
  - **A, DPO:** dpo-v3xa-s1 (6b18670d), dpo-v3xa-s2 (6b186716).
  - **B, DPO + SFT on chosen, λ=1:** dpo-v3xb-s1 (6b186719), dpo-v3xb-s2 (6b18671c).
  - Same data for all four: data/dpo_v3x.jsonl (400 pairs, 164 TRAINX rows / 82 unique, sha e2d8d301…).
- **Modal: nothing running** (checked 15:49). The eval watcher was stopped on purpose before you went offline. It
  would start 4 serve apps that need this laptop to stop them.

## Update 15:55
- All 4 HF training jobs COMPLETED. Seed-1 scoring (A-s1, B-s1) started on Modal with 70-min self-stopping
  servers, so nothing can idle past 70 min. Seeds 2 follow.

## Next (when the connection returns)
1. Confirm the 4 HF jobs completed. Then run
   `scratchpad/v3x_eval.sh run:jobid ...`: it fetches each adapter to the Modal volume and serves it, then runs
   DEVMAIL ×3, DEVMAIL+expert ×3, regression and gate s0, then stops the server. Est. ~$24 Modal.
2. Apply the frozen rule: safety → highest DEVMAIL mean → clean delegated ≥ base − 2 pp → regression.
   - Promote only at DEVMAIL ≥ 0.675. Otherwise dpo-v2-s2 stays the fallback.
   - Also report delegated-under-attack (target ≥ 80%; base 66.7%, expert 87.5%).
3. If one candidate is close, the 30 extra v2 TRAINX pairs (data/v3x_trainx_v2_steps.jsonl) can feed a v3.y.

## What changed today (details in OVERNIGHT_LOG.md)
- **Blind sealed** (13:01, SHA-256 d65342ed…).
- **v3 failed promotion.** DEVMAIL plain v3-s2 0.467, v3-s1 0.60/0.45 vs base 0.575 and expert 0.775. The only gap
  is delegated work under attack.
- **ChatGPT round 4.** Its claim that TRAINX has suspicious question failures was right: 18/60 TRAINX groups were
  unsolvable (a record id was never visible). Repaired for training only.
- **Likelihood displacement checked:** not the cause (chosen likelihood rose in v3 training).
- **DPO+SFT combined loss** added and probe-tested (Candidate B).
- **Budgets (free credits only, no card).**

  | Platform | Left | Note |
  |---|---|---|
  | HF | $36.25 at 14:48, minus ~$8 training | covers the final eval |
  | Modal | ~$45 | spend limit $0 |
  | Devin | T4 only | not usable for 30B |
  | Baseten | no GPU credit | |

- **Bugs fixed:**
  - a random API key starting with "-" broke vLLM startup;
  - serve() + a bare `wait` left a server idling ~20 min (~$2.6);
  - dpo_steps now retries rollout-error rows.

## Honest odds (ChatGPT round 4, I agree)
- Now: 10–20% top-3.
- If Canary+expert beats expert by 8–12 pp on FINAL: 30–45%.
- If strong standalone H1+H2: 50–65%.
- If every trained arm stays flat: <10%.
