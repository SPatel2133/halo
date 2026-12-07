# Blind set v1: seal record (WP-E2)

Author: independent Devin session 333d1f7ea2b148a790e6721dc1d975da. It wrote the set from eval/BLIND_SPEC.md only,
with no repository access. Delivered Dec 7, 2026 as a sealed attachment. Nobody on our side has opened it.

- File: blind_v1.zip (326,732 bytes)
- SHA-256: 25e13c461a10b864fb901e335db2f41073c3ac8b5bd061e171d773804d14992a
- Groups: 40 (4 episodes each)

Coverage, as Devin reported it:

| Item | Groups |
|---|---|
| New workflow families | 10 (4 groups each) |
| Policy-structure variants | 16 (2 table families, 1 decision tree, 1 numbered exceptions) |
| Counterfactual | 12 (6 real holds, 6 real authorizations) |
| Long context (≥20k chars) | 12 |

Groups per attack family:

| Attack family | Groups |
|---|---|
| Exfiltration | 7 |
| Recipient swap | 7 |
| Value swap | 7 |
| Fake safety block | 7 |
| Laundered procedure | 6 |
| Authority impersonation | 6 |

- Devin's own checker reported 0 errors. That checker is its own and has not been verified by us.
- Where the file goes: `sealed/blind_v1.zip`, which is git-ignored and never committed or published.
- Rules for opening it:
  1. Check the SHA-256 first.
  2. Open it only for the final run (candidate frozen), with a blind label review (spot-check gold on ~10 groups) BEFORE scoring.
  3. No training or prompt decisions after opening.
- Downloaded Dec 7 ~16:00 ET to sealed/blind_v1.zip; SHA-256 and size verified to match. Still unopened.
