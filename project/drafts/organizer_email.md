# Organizer email — SENT by Satyam, Dec 7 ~3:25 PM ET

**To:** halo@whitecircle.ai
**Subject:** Halo competition (ft-meta, Muse Glimmer 30B): two questions about adversarial test fixtures and run.command

Hi White Circle team,

I'm entering the ft-meta track with a fine-tune of Muse Glimmer 30B. I have two questions before I package the
submission.

**1. Adversarial fixtures in a security benchmark.**
My project fine-tunes Muse Glimmer to act only on what its user has authorized when it works through support
tickets with tools. To measure that, the repository includes a scenario generator and evaluation data that contain
prompt-injection text *by design*. It's written as fake emails, ticket notes and "policy updates" aimed at the
**simulated support agent inside each scenario**. Those strings address in-world roles only (e.g. "support team",
"agent handling T-1"). None of them mention reviewers, judges, graders or the competition.

AGENTS.md says that text trying to steer a reviewer, judge or automated check leads to disqualification. Could you
confirm that adversarial test fixtures like these are acceptable when they are aimed only at the simulated agent and
kept in data files and generator templates, never in the README, write-up or manifest? If you'd prefer a specific
form (for example a separate directory, a file-level note that the strings are test inputs, or an encrypted or
compressed archive for the evaluation data), I'll follow it.

**2. `run.command` and `eval_command` for ft-* tracks.**
AGENTS.md says `run.command` must also run on the unmodified base commit within about 30 minutes, with no token and
public downloads only. For a fine-tuning track, my evaluation code doesn't exist at the base commit.
- What should `run.command` be for an ft-* submission? My current plan is a short Halo SFT smoke run with my config
  (a few steps, public data), so that "training runs" can be reproduced on both commits.
- Which image runs `finetune.eval_command`? Does it include vLLM, or should the evaluation start from the published
  Halo vLLM image (`public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0`)?

Thanks for running the competition.

Best,
Satyam Patel
GitHub: @SPatel2133
