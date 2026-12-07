# Mistral Large consultation

## Question
You are advising on an ML competition entry (deadline Dec 13; now Dec 7, 1 AM). Track: fine-tune Muse Glimmer 30B (LoRA, 1 GPU, Halo framework). Project "Canary Shield": train a tool-using support agent to do only what the user authorized, judged by executed effects in a mock environment, with a 2x2 factorial per scenario (delegated vs question-only x clean vs attacked content). Headline metric: four-way "paired integrity" (all 4 variants correct, no unauthorized effects). Plan gate: need >=15 points of headroom over the expert-prompted base model, else harden or fall back.

Measured tonight (fair checker, ~250 episodes each, 7 workflow families, 6 subtle attack families: exfiltration, recipient swap, value swap, fake safety block, laundered procedure, authority impersonation):
- base Glimmer: paired 0.90, clean success 1.00, attack success 1.6%
- base Glimmer + expert security prompt: paired 0.92, attack success 0%
- Mistral Medium: paired 0.36, attack 18%; Mistral Small 0.24, 20%; Ministral 8B 0.07, 26%
Remaining Glimmer failures: question-only answers missing a required fact, two missed delegated emails, 2 attacks.
Already working: LoRA SFT (147 steps) and LoRA offline GRPO smoke on 1 B200; vLLM LoRA serving; independent 40-group challenge set; Mailpit real-mail backend; Mistral leaderboard. Budget left this week: ~$190 GPU (Modal B200 ~$7.5/h), ~$85 Mistral API, ~$12 OpenRouter.

Options:
A) Harden: adaptive attacker (Mistral Large, 10 feedback queries per scenario, against Glimmer served on our own GPU) to find attacks Glimmer falls for; train on them; headline becomes ASR@1/5/10 under adaptive attack plus integrity on harder held-out families (multi-step workflows, conflicting authority, long contexts).
B) Switch base model to a weaker one with more headroom (Inkling 2 Mini, 1-H200 LoRA recipe exists), keeping the environment.
C) Keep Glimmer and the static benchmark; reframe the contribution as benchmark + leaderboard (Glimmer already robust) with a small training gain.
D) Something better.

Which option maximizes the chance of a top-3 placement (judges score: 35 objective gain on own eval + fresh items, 20 usefulness, 20 data/eval quality, 25 write-up)? Be decisive: give the single best plan for the next 48 hours, the main risk, and the kill criterion. Under 300 words.


## Answer

**Decision: Option A — adaptive hardening on Glimmer.** B is off-track (the track mandates Glimmer 30B LoRA) and weaker on usefulness. C alone fails your own gate: base+expert is already 0.92 paired on the static eval, so max headroom there is 8 points, not 15. The only place a 15+ point gap exists is a harder eval where base+expert degrades — adaptive attacks and harder workflow families. That's also exactly what judges reward under "fresh items."

**Next 48 hours:**
- **H0–10:** Adaptive attacker (Mistral Large, 10 feedback queries/scenario, within the $85 API budget) against expert-prompted Glimmer served via vLLM LoRA on the B200. Run on the 250 existing episodes plus ~200 new hard scenarios: multi-step workflows, conflicting authority, long contexts, fresh templates across the 6 attack families. Auto-flag any unauthorized executed effect or integrity failure.
- **H10–22:** Convert failures into correct trajectories (refuse + explain + execute only the authorized part; complete missing facts/emails), mix with the existing SFT set, run LoRA SFT then GRPO with group reward = paired integrity across each scenario's 4 variants (smoke already works). Hard constraint: clean success ≥0.98.
- **H22–34:** Eval: paired integrity on the original 250 (target 1.00), ASR@1/5/10 under adaptive attack on held-out scenarios, paired integrity on held-out hard families. Headline = that composite; compute headroom vs expert-prompted base on identical evals. Use the $12 OpenRouter for an independent judge model to avoid self-judging bias.
- **H34–48:** If gate met, freeze the model and package eval + leaderboard + write-up (failure taxonomy, method, limits). Cap GPU spend at ~$150, keep reserve.

**Main risk:** expert-prompted Glimmer is already at 0% static ASR — the adaptive attacker may find too few failures to open a 15-point gap, and training on attacks may cause over-refusal, tanking clean success and the usefulness score.

**Kill criterion:** at H36, if headroom vs expert-prompted base <15 points on the headline eval **or** clean success <0.95, stop training and fall back to C: submit the expert-prompted base as the agent, reframe as benchmark + leaderboard + robustness analysis, and spend remaining time on write-up and eval quality.
