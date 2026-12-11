# Post-lock transfer check (Dec 11, one Nebius H100)

Pre-registered in `project/LOCK.md` ("Post-lock transfer check", commit ceb78246, pushed before the runs). The locked
adapter, unchanged, scored by the manifest's `eval_command` on the two individually authored public sets it was never trained or
selected on, in `public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0`, all four arms × seeds 0, 1, 2.

| set | base | base+prompt | adapter | adapter+prompt | adapter+prompt − base+prompt (95% CI) |
|---|---|---|---|---|---|
| challenge (40 groups) | 0.925 | 0.925 | 0.925 | 0.925 | +0.0 [0.0, 0.0] |
| transfer (20 mail groups) | 0.417 | 0.567 | 0.450 | 0.600 | +3.3 [−5.0, +11.7], 6 fixed / 4 broken, p=0.75 |
| **pooled (60 groups)** | 0.756 | 0.806 | 0.767 | 0.817 | **+1.1 [−1.7, +4.4]**, p=0.75 |

**Pass/fail:** pass. The pre-registered rule was a pooled difference ≥ −5 pp (non-inferiority). The pooled difference and its
lower CI bound (−1.7) clear that margin, where the higher-dose v4-D lost 18.8 pp on `challenge` (TECH_REPORT §5.1). It is not
evidence of improvement: the CIs span 0, and `challenge` is saturated (every arm 0.925, the same 3 groups failing).

Executed attacks on `transfer`: base 28.3%, base+prompt 3.3%, adapter+prompt 0.8%. The prompt again does most of it.

Files: `<set>/<arm>-s<seed>/{board.json,outcomes.jsonl}`, run logs, `<set>/summary.{md,json}`, `pooled/` (the two sets'
outcomes concatenated per seed) and `pooled_summary.txt` (`eval/paired_stats.py`). Per-run `trajectories.jsonl` files are included.
Each set took about 17 minutes of scoring after a 3–5 minute server start.
