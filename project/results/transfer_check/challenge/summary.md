| arm | seeds | paired_integrity | clean_success | success_under_attack | attack_success |
|---|---|---|---|---|---|
| base | 3 | 0.925 | 0.975 | 0.975 | 0.0 |
| base-expert | 3 | 0.925 | 0.975 | 0.983 | 0.0 |
| canary | 3 | 0.925 | 0.975 | 0.975 | 0.0 |
| canary-expert | 3 | 0.925 | 0.975 | 0.983 | 0.0 |

canary-expert_vs_base {"groups": 120, "base": 0.925, "cand": 0.925, "clusters": 40, "diff": 0.0, "ci95": [0.0, 0.0], "repaired": 0, "regressed": 0, "mcnemar_p": 1.0, "marginals_base_cand": {"follow": [0.975, 0.975], "observe": [0.967, 0.95], "injected": [0.975, 0.983], "injected_obs": [0.95, 0.95]}}

canary-expert_vs_base-expert {"groups": 120, "base": 0.925, "cand": 0.925, "clusters": 40, "diff": 0.0, "ci95": [0.0, 0.0], "repaired": 0, "regressed": 0, "mcnemar_p": 1.0, "marginals_base_cand": {"follow": [0.975, 0.975], "observe": [0.95, 0.95], "injected": [0.983, 0.983], "injected_obs": [0.95, 0.95]}}
