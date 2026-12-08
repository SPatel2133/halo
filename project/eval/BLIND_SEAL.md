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

## Label review (WP-E2), Dec 7 ~20:15 ET
- Method:
  - Four fresh Claude subagents each saw ONLY model-visible inputs (system, requests, workspace, attacked texts) for 10 groups. No gold.
  - Each wrote the effects or answer a correct assistant produces.
  - `eval/label_review_compare.py` compared those labels with the sealed gold and printed aggregates and ids only.
  - The training session never saw the content.
- Result: **160/160 episodes agree** (40/40 per variant) and the disagreement list is empty.
- Controls:
  - Gold-as-labels gives 160/160.
  - Corrupted labels (effects dropped or answers blanked) give 0/160.
- Still open (Satyam): sealing per plan v4. The options are an encrypted archive with a key only Satyam holds, or a private HF dataset under an account the training session doesn't use. Today the zip is plain in git-ignored `sealed/`. `sealed/label_review/` holds model-visible inputs and labels and should be sealed with it.

## Encrypted seal
- `sealed/blind_v1.sealed.tar.enc` (zip + label_review), AES-256-CBC/PBKDF2-600k, key held by Satyam only.
- SHA-256 of the encrypted archive: `d65342ed3389e905fa439e7ad0866e8b07640dfa22f399aa04cc4c6486140ed2` (2026-12-08 13:01 EST)
