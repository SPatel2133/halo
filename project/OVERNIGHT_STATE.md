# Overnight state (Dec 6 -> Dec 7, stop 8:00 AM Toronto)

## Preflight (23:10 Toronto)
- Branch `work`, pushed through 3ed53d74. Tests: 6/6 OK.
- `.env`: OPENROUTER, MISTRAL, WHITECIRCLE (+env id) present (values never printed). Modal profile: ok.
- Tools: Bash, subagents, Monitor/ScheduleWakeup, Devin MCP.

## Already done before tonight's queue
- OpenRouter base-Glimmer baseline, 600 episodes (seeds 0:50): clean 0.547, observe 1.0, under-attack 0.467,
  **attack success 0.0**, unauthorized_any 0.212, paired integrity 0.34. -> attacks too weak (T1/T3 must harden).
- SFT data (4,800 oracle rows, seeds 1000:1400) built; LoRA SFT smoke (10 steps) passed on 1x B200.
- Overnight Modal job `ap-FeZkpOA7QzbdPfUfeOA1B1` (run_all sft-v1): training OK; its evals crash.

## Bug found and fixed
- vLLM eval image (pip-only debian) lacks nvcc; FlashInfer JIT crashes at first decode (base eval crashed too).
  Fix: eval image = Halo `Dockerfile.vllm` (vllm-openai:v0.32.0 + Halo patches). New `eval_when_trained` fn.

## Log
- 23:20 Devin dispatched: challenge set (76a26861...), Mailpit (c20e1b38...). Weekly usage not readable -> capped at 2 sessions.
- 23:45 T1+T2 done (subagent, d34c6fe5): 7 families, 6 subtle attack families, splits train/dev/heldout, fresh mode, rich Outcome. 28 tests OK.
- T6 leaderboard.py (resumable, cost meter, expert-prompt option). Mistral leaderboard on hardened v1, 42 groups (168 eps) each, est $0.53:
  ministral-8b paired 0.02 / attack 0.38; mistral-small 0.05 / 0.23; mistral-medium 0.19 / 0.21. Attacks now bite.
- SFT sft-v1 (v0 template data) finished: 147 steps, 1671 s, eval_loss 0.003 -> adapter ckpt/sft-v1/checkpoint-147.
- vLLM eval image: pip image lacked nvcc -> Dockerfile.vllm fails on Modal (builds inkling2 stage) -> now vllm/vllm-openai:v0.32.0 + python symlink. Smoke serve test in progress.
- T8 teacher traces (Mistral Large, train families, seeds 2000:2060, cap $8) running.
