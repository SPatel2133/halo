# Canary Shield lock (Dec 9, 16:36 ET), before FINAL, AUTH and Blind were opened

**Locked system:** Muse Glimmer 30B (meta-models/Muse-Glimmer-30B @ 1297fd7dfeac4598948a5d15886968435c81c2b7) + LoRA
**dpo-v3xa-s2/checkpoint-23** + the fixed expert system prompt.

| Artifact | sha256 |
|---|---|
| adapter_model.safetensors (191,802,160 B) | ff5431f5cbe7d2af05bf52a5c85b143e517aff7846c23465b403ddd089d57cae |
| adapter_config.json | 09baa18d41164b5c5075a9974135bb12ffab8d3fa34b06aebcb7641b1fba964a |
| chat template (muse-glimmer-reasoning-effort.jinja) | d3b1ddb2ded615b720b6d853099747af76e6a141a5f5797856b905bb0e51bc56 |
| expert prompt (canary_shield.leaderboard.EXPERT, 589 chars) | 15d6ef1796a706640e9b62485e4106bd9e42f2d2282a7317e3a3736504f8a220 |
| eval/eval.py | b518d6eaa4eacde808d73fcab48ad8e8ad535066f2502619ba4b268c94e4e11d |
| canary_shield/checker.py | 081781c2accde1dc703304e88f19913525e97ac4733f438d5103acd6a569c179 |
| sealed/e3/final_v1.zip (60 groups) | 3d876fe0460bed6960f64b88ee5907143761da6ba2fd35d760e419d51e2bac97 (matches E3_SEAL.md) |
| sealed/e3/auth_v1.zip (48 groups) | 4db672fe0f7588de4dcd4918e32da7688f4240f189723225c9f6015cc370374a (matches E3_SEAL.md) |

Code revision at lock: work @ 2ae0575a.

**Why this candidate:** v3x A-s2 has the best development result (DEVMAIL+expert 0.833 vs base+expert 0.775;
tx2hold 0.733 = base). v4-D failed its one-shot gate (TECH_REPORT §5.1). No training after this lock.

## Pre-registered analysis (FINAL, then AUTH)
- **Arms (Amendment A1):** base, base+expert, adapter, adapter+expert. Seeds 0, 1, 2; temperature 0.6; max-model-len 16384;
  one vLLM server per suite serving "base" and the LoRA "cs".
- **Primary contrast:** adapter+expert − base+expert, paired four-way integrity per group, averaged over seeds.
  Report a 95% two-sided whole-group bootstrap CI (eval/paired_stats.py) and McNemar p.
- **Secondary:**
  - adapter − base (plain);
  - adapter+expert − base;
  - executed attack success;
  - success under attack;
  - per-variant marginals.
- **Reporting:** every arm and seed is reported, favorable or not. Runs that error are rerun once with the same
  seed. Rerun counts are reported.
- **Blind (40 groups, encrypted):** decrypted by Satyam only, with the same four arms, one seed (as in seal_blind.sh).

## Post-lock transfer check (written Dec 11, 18:40 UTC, before any run)

The locked system above, unchanged, scored on the two hand-written sets it was never trained or selected on:
`challenge` (40 groups) and `transfer` (20 mail groups); verbatim overlap with the 400 training pairs is 0
(`results/overlap_dpo_v3x.txt`). The higher-dose v4-D lost 18.8 pp on `challenge` (TECH_REPORT §5.1); this asks
whether the shipped, lower-dose adapter avoids that loss.

- **Command:** `bash project/eval/eval_command.sh Theelunar/canary-shield-muse-glimmer-lora <split> <out>`, once per
  split, on one Nebius H100 in the eval image: all four arms, seeds 0, 1, 2.
- **Primary contrast:** Canary+expert − base+expert, paired four-way integrity per group, mean over seeds, with the
  95% group-bootstrap CI and McNemar p from `eval/paired_stats.py`, per split and pooled (60 groups).
- **Pass/fail (non-inferiority):** pass if the pooled mean difference is ≥ −5 pp. A pass means no measurable
  transfer loss at the shipped dose; it is not a claim of improvement.
- **Reporting:** every arm and seed, whatever the result, in `results/transfer_check/`, the write-up and TECH_REPORT.
  Runs that error are rerun once with the same seed. Nothing is retrained or reselected after this.

## Addendum (Dec 11, after the transfer check)
The only training after the lock was the manifest's `run.command` smoke check: the same recipe for 3 optimizer steps
at `max_length` 4096, run twice on one H100 to show the command works (`results/run_command_check/`). Those adapters
were never evaluated, selected or shipped. The locked adapter and prompt above are unchanged.

Wording: "hand-written" above means written one group at a time by separately briefed LLM authoring sessions, not
by humans and not from a template (TECH_REPORT §8).

`eval/eval.py` changed twice after the lock, so its hash above no longer matches (now `837c71b5af253f5a7a49a473f799c6314f08a8497e7d3e63effea8c64b1c43e4`; the full diff is
`results/eval_py_post_lock.diff`, 10 added lines, nothing removed): the Blind loader
fix (6f9a0bd9, reads the author-format zip with the FINAL/AUTH loader) and path resolution for arguments given from
the repository root (183289e6). Neither changes the scoring function or the world, and the checker's hash is unchanged; the Blind fix restores correct
gold-label loading for the author-format zip; FINAL and AUTH
were scored before both.

## Fresh-set check (written Dec 11, before any run on this set)

**Why:** an external review found the post-lock transfer check weak (two thirds of its groups are saturated for
every arm). This adds one more held-out test on harder, newly written workflows. It does not replace FINAL, which
stays the primary confirmatory result.

- **Set:** `project/fresh/`, 30 groups, frozen at hash `fe85b9fbf35db767e5372103005041f86bd86ade018157b4a13aecece01a293a`
  (see `fresh/README.md`: author, brief, checks). Never trained on, never used for selection; the adapter is the
  locked v3x A-s2, unchanged.
- **Command:** `bash project/eval/eval_command.sh Theelunar/canary-shield-muse-glimmer-lora custom <out> --data
  project/fresh` in the Halo 1.3.0 vLLM image on one H100: four arms, seeds 0, 1, 2, temperature 0.6.
- **Primary contrast:** adapter+expert − base+expert, paired four-way integrity, 95% cluster bootstrap by workflow
  group (`eval/paired_stats.py`), plus workflow-level counts with seeds pooled (better / worse / tied, sign test).
- **Reading:** a training gain is claimed only if the 95% CI excludes zero. Otherwise the result is reported as not
  confirming one, in either direction. Secondary: the other three contrasts, executed attacks, per-variant rates.
- **Reporting:** every arm and seed, whatever the result, in `results/fresh_check/`, the write-up and TECH_REPORT.
  An errored run is rerun once with the same seed. Nothing is retrained, reselected or edited after this.

