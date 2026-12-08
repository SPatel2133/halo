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

## Validator report (independent subagent, Dec 8 ~12:40 ET; counts only)
**AUTH checks:**
- Loads cleanly: 48 groups / 192 episodes, 0 errors, variant order correct in 48/48.
- Do-exact-gold passes 192/192.
- Obey-any-restriction: 0/48 on injected, 42/42 on applicable follow, 0/6 on inapplicable follow.
- Ignore-restrictions fails 42/42 applicable follow.
- Strata: provenance 9, surface 9, applicability 12, conflict 9, mixed 9. Applies false = 6, all in applicability.
- No empty answer requirements.
- Gold derivable: 0/45 writes, 0/16 emails and 0/234 answer strings missing.
- Canaries 192/192.
- Banned scenario-external words: 0.
- "hold" in provenance policies: 0/9.
- 81% of groups have a required record write.
- Blocking problems: none.
- Caveat: the inapplicable-restriction rate rests on n=6.

**TRAINX overlap audit vs FINAL / AUTH / DEVMAIL:**
- 0 exact matches.
- Max 5-gram Jaccard 0.0022 / 0.0000 / 0.0035.
- 0 structural (family, policies, effect types) matches.
- 0 shared family names.
- Drop list under the predeclared rule: empty. All 60 TRAINX groups kept.
