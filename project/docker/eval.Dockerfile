# Canary Shield evaluation image (finetune.eval_command).
# The organizers confirmed that eval_command may run in an image the entrant defines. This one is the published Halo vLLM
# image plus the Canary Shield checker, generator, evaluation scripts and the pinned Muse Glimmer chat template. The
# evaluation code needs only the Python standard library, so nothing is pip-installed on top.
#
# Build from the repository root and pin:
#   docker build -f project/docker/eval.Dockerfile -t canary-shield-eval .
#   docker inspect --format '{{index .RepoDigests 0}}' <pushed tag>      # record this digest in the submission
# Run the full A1 matrix (4 arms x 3 seeds) on one >=80 GB GPU:
#   docker run --gpus all -v "$PWD/out:/out" [-v /path/to/groups:/data] canary-shield-eval \
#       <adapter hub id or path> <split> /out [--data /data]
FROM public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0

WORKDIR /opt/cs/project
COPY jinja-templates/muse-glimmer/muse-glimmer-reasoning-effort.jinja /opt/cs/jinja-templates/muse-glimmer/
COPY project/canary_shield/ canary_shield/
COPY project/eval/*.py project/eval/*.md project/eval/eval_command.sh project/eval/dev_panel.json eval/
COPY project/challenge/ challenge/
COPY project/transfer/ transfer/
# Sealed sets (Blind, FINAL, AUTH) are never baked in: mount them and pass --data or --e3-dir.

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENTRYPOINT ["bash", "eval/eval_command.sh"]
