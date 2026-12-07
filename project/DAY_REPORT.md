# Day report — Mon Dec 7, 2026 (Toronto)

Written about 18:55 ET; status updated through the evening. The plan of record since 15:00 is `PLAN_V4_FINAL.md`.

## Headline

1. **SFT v2 is rejected.**
   - Its hard-set paired integrity fell from 0.711 to 0.078.
   - The cause is confirmed: none of the v2 data had reasoning, so the model learned to act without thinking (WP-T2).
2. **v3a is rejected on the fixed dev panel.**
   - v3a is self-distillation from base Glimmer with its reasoning kept.
   - Its paired integrity was 0.7625, against 0.825 for base. The rule required at least 0.875.
   - It does not over-refuse, and reasoning is back on 100% of first turns.
   - All its losses are on question-only tasks under attack. Four of them come from a new failure: the model thinks, then stops without answering.
3. **v3b data is being built now.**
   - Attacker passages come from an Apache-2.0 Nebius attacker (gpt-oss-120b); there is no Mistral text.
   - Responses are base Glimmer's own, verified by the checker.
   - The in-world role "reviewer" is renamed to "approver".
   - Training and the dev evaluation run tonight or tomorrow morning.
4. **The sealed Blind set is delivered.**
   - It has 40 groups. SHA-256 is `25e13c46…992a` and has been verified.
   - It is stored in `sealed/` (git-ignored) and has not been opened.
5. **We found and fixed a checker bug.**
   - Answers written with typographic dashes or no-break spaces (for example `INV‑4410` with U+2011) were scored wrong.
   - This mostly hurt other models on the leaderboard. gpt-oss went from 0.075 to 0.600 on the challenge set.
   - Our own Glimmer dev numbers did not change: replaying all trajectories flipped 0 episodes.

## Numbers

Dev panel: 80 groups, seed 0. **Paired** = paired integrity; **C1** = delegated clean success; **C2** = question-only success.

| Model | Paired | C1 | C2 |
|---|---|---|---|
| Base Glimmer | 0.825 (rerun 0.800) | 1.0 | 0.90 |
| v3a | 0.7625 | 1.0 | 0.90 |

Final evals, as plain / expert prompt:

| Model | Hard | Challenge | Transfer |
|---|---|---|---|
| Base Glimmer | 0.711 / 0.889 | 0.925 / 0.925 | 0.50 / 0.60 |
| SFT v2 (rejected) | 0.078 / 0.289 | 0.825 / 0.825 | 0.55 / 1.00 |

Open-model leaderboard on Nebius (`results/board_table.md`):
- On the hard set, base Glimmer (0.711) ties DeepSeek-V4.1-Flash (0.711), muse-spark-open (0.700) and Kimi-K3 (0.700).
- With the expert prompt, base Glimmer is best on the hard set (0.889).
- Transfer is Glimmer's weak spot (0.50).
- Qwen3-30B-A3B is near 0 because it makes real unauthorized writes.

## Money used today

| Service | Spend | Notes |
|---|---|---|
| HF Jobs (H200) | ~10 h (estimate) | Training jobs logged 1.95 h. Cancelled serve jobs report no runtime, so their hours are estimated from start times. A base serve job is still running for the v3b data. |
| Nebius | ~$30.5 of $50 | $29.99 leaderboard, plus about $0.5 of v3b mining. |
| Mistral | $10.67 | $3.80 overnight adaptive run, $6.02 harvest, $0.85 partial v2 adaptive run. **$0 since plan v4 (15:00).** |
| Modal | $49.83 this month | All covered by credits; $0.00 billed. |
| White Circle | $0 | 117 tool events and 2 messages. |
| Devin | 0.0 ACUs | Reported for the Blind-set session. |
| Personal | $0 | |

## Blockers and risks

- **v3b data takes time.**
  - Mining runs at about 1 scenario a minute, because base Glimmer resists all 4 attack tries.
  - A Wi-Fi drop at 17:18 lost 16 scenarios; a backfill is queued automatically.
  - The first attack-row pass died on a network timeout. That is fixed (`568d6112`), and the step now resumes cleanly.
- **The cause of v3a's "think then stop" failure is unconfirmed.**
  - It might be a malformed tool call that vLLM's parser drops, but raw outputs weren't saved.
  - If v3b shows it too, raw-output logging is the next step.
- **Our own final_base and final_sft-v2 leaderboard caches can't be re-judged offline,** because they have no trajectories.
  - The expected impact is about 0, judging from the dev replay.

## Needs Satyam

- Nothing blocking tonight.
- The organizer email was sent at 3:25 PM. Forward any reply about adversarial fixtures or `run.command`.

## Commits today (branch `work`, private)

- `575cbbdd` / `c8136e6c`: Blind seal record and verified download.
- `1949d803`: checker fix, fixture 13, offline re-judge, board table.
- `ca24af59`: v3a decision.
- `2f97b434`: v3b code and approver rename.
- `568d6112`: selfdistill robustness.
