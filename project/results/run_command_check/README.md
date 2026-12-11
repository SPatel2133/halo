# run.command check, Dec 11 (one Nebius H100 80 GB)

The manifest's `run.command` was run in `public.ecr.aws/whitecircle/halo:hopper-1.3.0` (checkout mounted at
/workspace, PYTHONPATH=/workspace), first on a clean clone of whitecircle/halo at `base_commit` 4a6c0a60 with an
empty HF cache (`base_commit.log`), then on the submission tree (`submission.log`). `summary.out` is the driver's output.

On both, unchanged: the recipe and the 400 pairs download from `Theelunar/canary-shield-pairs` @ 3f6ba791 into /tmp,
the config parses, Muse Glimmer 30B downloads and loads, the LoRA attaches (95,846,400 trainable parameters) and DPO
training starts: 3 min 6 s from a cold cache to the first training step. The first step then runs out of GPU memory
(76 GiB in use, 3.8 GiB more requested): the recipe (max_length 12288, gradient checkpointing, one GPU) needs more
than 80 GB. It was trained on 141 GB H200s, which is the hardware the manifest names. No H200 was available on Nebius
on Dec 11, so the full 3-step run was not timed here; `minutes: 10` is an estimate (about 3 min of setup measured
here, plus 3 optimizer steps at the H200 rate of the full run, 23 steps in about 45 min).
Nothing was written inside the repository tree.
