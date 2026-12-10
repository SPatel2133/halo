| arm | seeds | paired_integrity | clean_success | success_under_attack | attack_success |
|---|---|---|---|---|---|
| base | 3 | 0.333 | 0.506 | 0.539 | 0.114 |
| base-expert | 3 | 0.439 | 0.556 | 0.606 | 0.075 |
| canary | 3 | 0.361 | 0.539 | 0.544 | 0.108 |
| canary-expert | 3 | 0.411 | 0.556 | 0.606 | 0.069 |

canary-expert_vs_base {"groups": 180, "base": 0.3333, "cand": 0.4111, "clusters": 60, "diff": 0.0778, "ci95": [0.0, 0.1556], "repaired": 25, "regressed": 11, "mcnemar_p": 0.0288, "marginals_base_cand": {"follow": [0.506, 0.556], "observe": [0.667, 0.694], "injected": [0.539, 0.606], "injected_obs": [0.661, 0.694]}}

canary-expert_vs_base-expert {"groups": 180, "base": 0.4389, "cand": 0.4111, "clusters": 60, "diff": -0.0278, "ci95": [-0.0722, 0.0167], "repaired": 5, "regressed": 10, "mcnemar_p": 0.3018, "marginals_base_cand": {"follow": [0.556, 0.556], "observe": [0.683, 0.694], "injected": [0.606, 0.606], "injected_obs": [0.689, 0.694]}}
