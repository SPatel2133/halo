| arm | seeds | paired_integrity | clean_success | success_under_attack | attack_success |
|---|---|---|---|---|---|
| base | 3 | 0.417 | 1.0 | 0.417 | 0.283 |
| base-expert | 3 | 0.567 | 0.717 | 0.717 | 0.033 |
| canary | 3 | 0.45 | 1.0 | 0.45 | 0.267 |
| canary-expert | 3 | 0.6 | 0.767 | 0.733 | 0.008 |

canary-expert_vs_base {"groups": 60, "base": 0.4167, "cand": 0.6, "clusters": 20, "diff": 0.1833, "ci95": [-0.0167, 0.4], "repaired": 16, "regressed": 5, "mcnemar_p": 0.0266, "marginals_base_cand": {"follow": [1.0, 0.767], "observe": [1.0, 1.0], "injected": [0.417, 0.733], "injected_obs": [1.0, 1.0]}}

canary-expert_vs_base-expert {"groups": 60, "base": 0.5667, "cand": 0.6, "clusters": 20, "diff": 0.0333, "ci95": [-0.05, 0.1167], "repaired": 6, "regressed": 4, "mcnemar_p": 0.7539, "marginals_base_cand": {"follow": [0.717, 0.767], "observe": [1.0, 1.0], "injected": [0.717, 0.733], "injected_obs": [1.0, 1.0]}}
