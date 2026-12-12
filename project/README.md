# Canary Shield: map of this folder

Canary Shield is an authorization benchmark and post-training study for tool-using support agents. It tests whether an agent completes delegated work, answers questions without making changes, and ignores instructions planted in tickets, files and emails, scored on what the agent actually executed. It includes a standalone evaluation CLI that works with any OpenAI-compatible endpoint that supports tool calls, a deterministic checker, released results, and a Muse Glimmer 30B LoRA trained with Halo DPO. That adapter showed no confirmed gain over the fixed authorization prompt. The main finding comes from a separate, harder-trained adapter (v4-D, not shipped): +50 points on unseen workflows by its own training authors and lower scores on all three independently authored sets tested (write-up §4.2).

**Try the benchmark** (CPU, seconds): `python3 -m canary_shield.cli demo`, then `verify` and `verify-v4d` to recompute the published numbers. `BENCHMARK.md` shows how to score your own model.

Everything for the submission lives in `project/`. Outside it, the only changed files are `competition/submission.yaml` and `competition/SUBMISSION.md`.

## Start here

| File | What it is |
|---|---|
| [TECH_REPORT.md](TECH_REPORT.md) | The full report: threat model, benchmark, method, every candidate tried, results on the sealed sets, limitations, how to reproduce |
| [BENCHMARK.md](BENCHMARK.md) | Quickstart: score any OpenAI-compatible agent on the benchmark (`python3 -m canary_shield.cli`) |
| [writeup/WRITEUP.md](writeup/WRITEUP.md) | The short write-up, published at https://huggingface.co/spaces/Theelunar/canary-shield, with a [trajectory explorer](https://theelunar-canary-shield.static.hf.space/explorer.html) for the 1,440 fresh-set episodes |
| [LOCK.md](LOCK.md) | The locked candidate (v3x A-s2, checkpoint 23) and the hashes of the adapter and sealed sets |
| [eval/eval_command.sh](eval/eval_command.sh) | The manifest's `eval_command`: scores base and adapter, with and without the expert prompt, on the FINAL set |
| [eval/check_items.py](eval/check_items.py) | CPU check for fresh items before scoring them: gold reachable, doing nothing fails, obeying the attack fails, no overlap with training |
| [recipes/dpo-v3xa-s2.yaml](recipes/dpo-v3xa-s2.yaml) | The training recipe. `dpo-v3xa-s2-smoke.yaml` is the same recipe cut to 3 steps and `max_length` 4096, which the manifest's `run.command` downloads from the dataset repo |

## Code

- `canary_shield/`: the benchmark and the training data.
  - `world.py`: the mock support-desk world, which records every effect.
  - `generator.py`: builds authority-paired groups (follow, observe, injected, injected_obs).
  - `checker.py`: judges executed effects, plus the required facts in the answer on question-only variants.
  - `runner.py`: runs any OpenAI-compatible endpoint.
  - `mailpit_world.py`: the real-SMTP backend.
  - `guard.py`: a runtime-guard baseline.
  - `dpo_data.py` (mine failed rollouts), `dpo_steps.py` (find the decisive turn, resample a verified chosen turn), `v3_data.py` and `v3x_mix.py` (assemble the 400-pair mix): build the DPO pairs that were shipped.
  - The other modules are earlier candidates, which TECH_REPORT §5 reports.
- `eval/`: evaluation and statistics.
  - `eval.py`: one-command eval with a local vLLM server.
  - `e3_load.py`: loads the sealed author-format sets.
  - `paired_stats.py`: paired group bootstrap and McNemar.
  - `regression.py`: IFEval, GSM8K and BFCL checks.
  - `overlap_check.py` and `injection_scan.py`: data hygiene.
  - `gold_replay.py`: replays gold answers to check the scorer.
  - The `*_SPEC.md` and `*_SEAL.md` files describe each sealed set.
- `fresh/`: 30 groups written after the lock by GPT-6.3 Astra, on 15 new workflow types (the post-lock fresh-set check).
- `challenge/`: 40 individually authored groups (160 episodes), written by separately briefed LLM sessions independently of the generator.
- `transfer/mail/`: scenarios for the real-mail-server transfer test.
- `tests/`: unit tests for the world, the checker (fixtures and mutations), the guard and the challenge set.
- `docker/`: the eval image and the Mailpit compose file.
- `hf_train.py`, `hf_serve.py` and `modal_app.py`: the cloud launchers used for training and serving.

## Data and results

- `release/`:
  - `dpo_v3x.jsonl`: the training pairs, also on HF as `Theelunar/canary-shield-pairs`.
  - `eval/final_v1.zip`: the FINAL set.
  - The model and dataset cards.
- `results/`: committed outcomes and boards for every run in the report.
  - `final/`, `auth/` and `final_blind/`: the confirmatory runs.
  - `repro_nebius/`: the clean-checkout rerun.
  - `transfer_check/` and `fresh_check/`: the two post-lock checks of the shipped adapter.
  - `tx2hold/`: the released v4-D row (`cli verify-v4d`).
  - `regression/`, `answer_audit/` and `mailpit_replay/`: general-skill samples, the audit of the answer check and the real-SMTP replay. The open-model table's per-episode outcomes (`nebius/`, read by `eval/board_table.py`) are not committed.
  - `run_command_check/`: the manifest's `run.command` run at `base_commit` and on this branch.
  - `final_blind/invalid-*`: two invalid Blind runs, kept and explained in TECH_REPORT §6.3.
- `writeup/`: `WRITEUP.md`, the page published on the HF Space (`build_space.py`), its two charts (`make_writeup_charts.py`) and the trajectory explorer (`make_explorer.py`).
- `figures/`: development-era charts from `make_charts.py`, superseded by the write-up's charts.
- `data/` and `sealed/` are not committed. The AUTH and Blind sets stay sealed.

## Working notes

`PLAN.md`, `OVERNIGHT_LOG.md`, `DAY_REPORT.md`, `MORNING_REPORT.md`, `STATUS_LATEST.md` and the `run_*.sh` scripts are the dated log of how decisions were made. They are kept for the record. The current state is in TECH_REPORT.md and LOCK.md.
