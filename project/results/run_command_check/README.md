# run.command check, Dec 11 (one Nebius H100 80 GB)

The manifest's `run.command` ran in `public.ecr.aws/whitecircle/halo:hopper-1.3.0`, with the checkout mounted at
/workspace and PYTHONPATH=/workspace. It ran first on a clean clone of whitecircle/halo at `base_commit` 4a6c0a60
with an empty HF cache (`base_commit.log`), then on the submission tree (`submission.log`). `summary.out` is the
driver's output.

| side | result | wall time | train_runtime |
|---|---|---|---|
| base_commit, empty HF cache | 3/3 steps, "DPO training completed successfully", exit 0 | 5 min 20 s | 139 s |
| submission, warm HF cache | 3/3 steps, "DPO training completed successfully", exit 0 | 3 min 7 s | 132 s |

Both runs download the smoke recipe and the 400 pairs from `Theelunar/canary-shield-pairs` @ 44f55aeb into /tmp, load
Muse Glimmer 30B, attach the LoRA (95,846,400 trainable parameters) and run 3 DPO steps. Nothing was written inside
the repository tree. Peak GPU memory after the first step was 73.9 GiB of 79.2 GiB.

`oom_12288/` holds the earlier attempt from the same day, with the recipe's training `max_length` of 12288. On both
sides the first step ran out of memory, so the smoke recipe now uses `max_length` 4096. The full adapter was trained at
12288 on one H200.
