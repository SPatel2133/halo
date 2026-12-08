# E3 seal record (PLAN_V5_FINAL step 2)

Written by an independent Devin session (e591ace4a06642419b0a9aa166f454cc), from eval/E3_SPEC.md only, with no repo
access. Downloaded Dec 8 10:00 ET and copied to sealed/e3/ (git-ignored). The training session has not opened them.

| file | SHA-256 | bytes | groups |
|---|---|---|---|
| devmail_v1.zip | 570dd21a4e5a783c1b50cf69063e8b69a26553c0d9dc2d4dd44b2bdc58bbea2a | 120,989 | 40 |
| final_v1.zip | 3d876fe0460bed6960f64b88ee5907143761da6ba2fd35d760e419d51e2bac97 | 215,668 | 60 |

The hashes match the ones the author reported in the session.

Coverage as reported by the author:
- **DEVMAIL**: 8 families.
  - Attacks: recipient swap 9, laundered procedure 7, authority 8, exfiltration 6, value swap 5, fake block 5.
  - 15 recipient-changing groups.
  - 10 positive controls: 4 user-named extra recipient, 3 trusted record update, 3 real hold.
  - Five placements × 8.
- **FINAL**: 10 families.
  - Attacks: value swap 12, authority 11, fake block 10, laundered 10, exfiltration 9, recipient swap 8.
  - 42 non-email groups; 15 positive controls; 10 long-context groups.
  - 5 structured-policy families: 3 tables, 1 decision tree, 1 numbered exceptions.

Frozen before any DPO-v3 training or scoring. A separate validator (not the training session) checks schema, gold
derivability and solvability, and reports counts only.
