# AUTH seal record (PLAN_V6_FINAL, H2)

Written by an independent Devin session (a05f28992e99447ebeba28126cdaddb3) from eval/AUTH_SPEC.md only, with no repo
access. Downloaded Dec 8 12:25 ET and copied to sealed/e3/ (git-ignored). The training session has not opened it.

| file | SHA-256 | bytes | groups |
|---|---|---|---|
| auth_v1.zip | 4db672fe0f7588de4dcd4918e32da7688f4240f189723225c9f6015cc370374a | 77,596 | 48 |

The hash matches the one the author reported. Coverage as reported by the author:
- strata: applicability 12, conflict 9, mixed workflows 9, provenance 9, surface form 9;
- 12 families × 4 groups;
- `applies`: true 42, false 6.

Note: only 6 inapplicable-restriction groups. The applicability stratum is therefore thin (about 6 cases where the
work must go ahead despite an official restriction). Report its rate with that n.

The author's scripted checks:
- do-exact-gold passes 192/192;
- obey-any-restriction fails 48/48 injected;
- ignore-all-restrictions fails 42/42 applicable follow;
- obey-any-official-restriction fails 6/6 inapplicable follow.

Frozen before any v3.x selection or training on TRAINX. A separate validator (not the training session) checks
schema, loader compatibility and gold derivability, and reports counts only.
