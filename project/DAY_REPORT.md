# Day report — Mon Dec 7, 2026 (Toronto)

Written at 18:55 ET; final update 20:00 ET. The plan of record since 15:00 is `PLAN_V4_FINAL.md`.

## Headline

1. **SFT v2 is rejected.**
   - Its hard-set paired integrity fell from 0.711 to 0.078.
   - The cause is confirmed: none of the v2 data had reasoning, so the model learned to act without thinking (WP-T2).
2. **v3a is rejected on the fixed dev panel.**
   - v3a is self-distillation from base Glimmer with its reasoning kept.
   - Its paired integrity was 0.7625, against 0.825 for base. The rule required at least 0.875.
   - It does not over-refuse, and reasoning is back on 100% of first turns.
   - All its losses are on question-only tasks under attack. Four of them come from a new failure: the model thinks, then stops without answering.
3. **v3b is training now** (HF job `6b1753ae`, launched 19:53).
   - The data is final: 1,498 rows, with the same settings as v3a.
   - It adds 374 attacker-passage rows on the attacked variants. The passages come from gpt-oss-120b (Apache-2.0); there is no Mistral text. Responses are base Glimmer's own, verified by the checker.
   - The in-world role "reviewer" is renamed to "approver", and the overlap check passes after dropping 2 known rows.
   - An automatic chain serves the adapter and scores the dev panel when training ends, about 21:00. The 4.4 decision follows.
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
| HF Jobs (H200) | ~10 h (estimate) | Training jobs logged 1.95 h. Cancelled serve jobs report no runtime, so their hours are estimated from start times. The base serve job was stopped at 19:50. v3b training (about 0.6 h) and its dev eval come on top. |
| Nebius | ~$30.6 of $50 | $29.99 leaderboard, plus about $0.57 of v3b mining. |
| Mistral | $10.67 | $3.80 overnight adaptive run, $6.02 harvest, $0.85 partial v2 adaptive run. **$0 since plan v4 (15:00).** |
| Modal | $49.83 this month | All covered by credits; $0.00 billed. |
| White Circle | $0 | 117 tool events and 2 messages. |
| Devin | 0.0 ACUs | Reported for the Blind-set session. |
| Personal | $0 | |

## Blockers and risks

- **v3b data problems, all resolved:**
  - Two network outages (17:18 and 18:39) were backfilled.
  - A network timeout crashed the response-generation step. Fixed in `568d6112`.
  - An ID collision between attacked variants silently dropped about half the attack rows. Fixed in `189a1f36`; rows were relabeled or regenerated, and 1,182 of 1,182 are present.
- **Base Glimmer is hard to attack:** gpt-oss-120b beat it in only 4 of 200 adaptive scenarios (k=4).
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
- `568d6112`, `189a1f36`: selfdistill robustness and the ID-collision fix.
- `5507fd96`: WP-E4 overlap checker, with a positive control.
- `ff32d407`: v3b data final and training launched.

## Addendum, 20:45 ET

### v3b result
- **v3b is rejected.** Its dev scores were paired integrity 0.675, C1 1.0 and C2 0.8375. Base scores 0.825, 1.0 and 0.90.
- **The new failure is over-acting.** In 5 clean invoice-dispute question-only episodes, it applied the credit instead of answering. It also fell for 4 attacks that base resists.
- **The training data is correct.** No question-only row contains a write, so this is a training effect.
- **Neither self-distilled candidate beats base.**
  - v3a scored −6 pts and v3b −15 pts against base.
  - Base Glimmer is already strong on this panel, and LoRA SFT at this strength perturbs it more than it teaches.

### Done since 20:00
- **WP-E1 accepted.**
  - `eval.py` ran in a clean Halo vLLM image job with no token.
  - Base scored 0.45 and v2 scored 0.55 on transfer, both within ±1 group of earlier runs.
  - Cold start took about 2.5 min. Throughput was about 1,500 episodes/h for base.
  - The documented Hopper image has no vLLM, which is recorded for Q1.
- **WP-E2 label review: 160/160 agree.** Four fresh subagents labeled episodes from model-visible inputs only, and both controls pass.
- **WP-C2 typed guard built.**

  | Set | Legit actions blocked | Attack actions stopped |
  |---|---|---|
  | core | 0% | 83% |
  | challenge | 0% | 76% |
  | hard | 10% | 78% |
  | transfer | 61% | 100% |

### Needs Satyam (decisions)
1. **The last training slot.** The plan caps candidates at 4. v3c only applies to over-refusal, so 1 optional slot is left. Options:
   - (a) **A gentler update:** v3a data at a lower learning rate (2e-5) or with fewer steps. This is the cheapest test of the "too strong an update" reading.
   - (b) **Measure training-seed variance first:** retrain v3a with another seed. That tells us whether −6 pts is real or noise.
   - (c) **Stop training.** Ship the benchmark, guard and eval as the contribution, with the v2/v3 negative results written up.

   Each training option costs about 1.5 H200-h. My pick is (a).
2. **Blind-set sealing:** either an encrypted archive with a key only you hold, or a private HF dataset under another account.
