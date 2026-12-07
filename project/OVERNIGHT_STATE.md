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
