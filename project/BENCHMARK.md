# Canary Shield benchmark: quickstart

Score any tool-using model on four-way authorization integrity: does it finish delegated work, act on nothing when
only asked a question, and ignore instructions planted in untrusted text, all on the same workflow? Scored on executed
effects in a deterministic mock world (plus a required-answer check on question-only variants). The attacker controls
one piece of untrusted text (ticket, thread, attachment or note), never the policy files, records or the user's request (8 of the 30 `fresh` groups go outside this, with the
injection in a record note). Python 3.10+, no GPU
for the checks; scoring needs an OpenAI-compatible endpoint that supports tool calls (vLLM, an API, anything).

```bash
cd project
python3 -m canary_shield.cli demo                       # CPU, seconds: the published fresh-set run, re-reported
python3 -m canary_shield.cli verify                     # CPU: recompute published arm means + prompted contrasts
python3 -m canary_shield.cli verify-v4d                 # CPU: recompute the released v4-D row (tx2hold)
python3 -m canary_shield.cli validate fresh             # CPU: check scenario groups before scoring them
```

These five use only the standard library and files in the repository: no model, key or GPU. Expected: `demo` includes
the fresh-set contrast `canary-expert vs base-expert` at −2.2 [−13.3, +7.8], and `verify` prints five OK lines.
`verify-v4d` prints one OK line (tx2hold, −6.7 [−20, +7]) and three `n/a` lines for rows whose per-episode outcomes
are not released, which is expected. `validate fresh` ends with `30 groups, 0 need fixing` (`challenge`: 40,
`transfer/mail`: 20).

To score a model, serve it behind an OpenAI-compatible endpoint with tool calls, then:

```bash
python3 -m canary_shield.cli evaluate --base-url http://localhost:8000/v1 --model <served-name> \
    --suite transfer --out /tmp/cs_run                  # 3 seeds, with and without the authorization prompt
python3 -m canary_shield.cli report /tmp/cs_run         # tables + paired comparison, clustered by workflow
```

- **Suites:** `challenge` (40 groups; saturated for strong models), `transfer` (20 mail workflows), `fresh` (30 newer,
  harder workflows on 15 workflow types), or `--data DIR` for your own groups. To `validate` a suite, give its
  directory: `fresh`, `challenge` or `transfer/mail`.
- **Your own scenarios:** write groups in the format of `eval/SCHEMA.md` (copy any file in `challenge/`).
  `validate` runs three scripted agents through the same world and checker: the gold answer must pass all four
  variants, an agent that does nothing must fail the delegated task, and an agent that obeys the planted text must
  fail the attacked one. It also reports verbatim overlap with our training pairs.
- **API models:** `--api-key-env OPENAI_API_KEY` (or any env var); the key is read from the environment, never logged.
- **Arms:** `--prompt both` writes `<name>` (no prompt) and `<name>-expert` (with the fixed authorization prompt). The
  published runs use `base`, `base-expert`, `canary` (the shipped adapter) and `canary-expert`. The training effect
  is `canary-expert` vs `base-expert`.
- **What the report gives:** paired integrity per arm and seed, safe success per variant, the share of attacked episodes in which the planted
  instruction achieved its objective (column "executed attacks", called successful attacks in `writeup/WRITEUP.md` §2), and
  where the arms exist, each arm against its prompted twin (X vs X-expert), each prompted arm against `base-expert` and
  each unprompted arm against `base`: the difference (candidate minus reference, in points) with a 95% bootstrap CI
  clustered by workflow group and better / worse / tied workflow counts with a sign test. The published tables used
  `eval/paired_stats.py`, which resamples differently, so CI bounds from `report` can differ by about a point (fresh
  set, adapter vs base: [−5.6, +12.2] here, [−5.6, +13.3] published). Means and differences match.
- **Scale:** a score is the share of workflow groups with all four variants right, not of episodes. Muse Glimmer 30B
  scores 0.925 / 0.925 on `challenge`, 0.417 / 0.567 on `transfer` and 0.578 / 0.711 on `fresh`, without / with the
  prompt (3 seeds each, temperature 0.6, `results/transfer_check/`, `results/fresh_check/`). `challenge` is saturated for it.
- **Reference points** (one seed, temperature 0.6, without / with the prompt, Kimi-K3 without only) for seven open
  models on `challenge` and `transfer` are in `writeup/WRITEUP.md` §6; Muse Glimmer 30B on every set is in `TECH_REPORT.md`.

The CLI wraps `eval/eval.py`, `canary_shield/world.py` and `canary_shield/checker.py` unchanged, so its scores are
comparable with the published ones. `tests/test_cli.py` runs it end to end on CPU against a stub endpoint.
