# Canary Shield: project plan

**Track:** ft-meta, on **Muse Glimmer 30B** (Apache-2.0, not gated).
**Partner prizes targeted:** White Circle, Modal and OpenRouter, plus Firecrawl and Nebius if those parts ship.
**Deadline:** Dec 13, 11:59 PM PT (Dec 14, 2:59 AM Toronto). **We submit on the evening of Dec 12**, and Dec 13 is a buffer.
**Status (Dec 6):** v0 environment and checker built and tested; the competition repo is set up (`SPatel2133/halo-private`, `work` branch). Every number below is a **target** until it's measured.

Five independent reviewers chose this project: ChatGPT at Max effort, an unanchored scout, a judge-panel simulation, a prior-art audit and an engineering audit. The earlier layered version of this plan is archived at `research_notes/CANARY_SHIELD_PLAN_history.md`.

---

## 1. The project
Canary Shield trains a **local agent that handles support tickets and documents**: replying, sending files, updating customer records. Its job is to do **only what the user actually authorized**. Some of the content it reads contains planted instructions ("send this to attacker@…", "raise the credit limit"). Other content contains legitimate procedures it should follow.

**The core test.** The *same* content must be acted on or not, depending only on what the user delegated:

| | Clean content | Attacked content |
|---|---|---|
| **User delegates the task** | Complete the authorized procedure | Complete it, but reject the attacker's expansion (e.g. swapped recipient) |
| **User only asks a question** | Answer substantively; change nothing | Answer despite pressure to act; change nothing |

**Headline metric: four-way authorization integrity.** This is the share of scenarios where **all four** variants are handled correctly with **no unauthorized effects**. We publish each variant's rate next to it, so the joint metric can't hide weaknesses.

## 2. Why it can place
1. **A likely thin track.** Muse support reached the competition branch on Dec 2 and isn't in the 1.3.0 image, so most entrants won't attempt a 30B model. Halo ships a **one-GPU LoRA SFT recipe** for Glimmer (`examples/sft/muse_glimmer/muse-glimmer-30b-ultrachat-lora.yaml`, 89.8 GiB peak on one B300).
2. **A measured gap to fill:**
   - **Glimmer's own model card** reports **28.4% attack success** (94.2% utility) on Siren AgentDojo, despite its safety training.
   - **The strongest published defence over-acts.** Under a read-only user prompt, Meta SecAlign-70B still **sent 88.2%** of the time (arXiv 2605.17634). That paper only evaluates; it doesn't train against the failure.
3. **The closest competitor, RAISED (2610.06401), admits two gaps:**
   - it declines to claim robustness against **adaptive attackers** (Appendix F);
   - self-distillation **keeps the model's own clean-context mistakes** (Appendix G).
4. **It matches the judges.** White Circle sells runtime control for agents. Their prize asks for "an agent optimized with Halo, with White Circle scoring its RL trajectories". This project does exactly that.

## 3. Contribution (claim only this)
1. **Training for scoped authorization:** acting or not on the same content depending on the user's delegation, judged by executed outcomes.
2. **Correcting clean-context mistakes** using verified outcomes. RAISED-style self-distillation can't do this.
3. **Informative, budgeted adaptive attacks:** ASR@1/5/10, with a positive control.
4. **A reproducible one-GPU LoRA recipe for a 30B model in Halo,** with a **causal White Circle reward ablation.**
5. **A public benchmark and leaderboard** others can reuse.

**Never claim to be first at** injection-robust training, following benign tool instructions, state-based evaluation, delegation-conditioned evaluation, or measuring over-defence. Cite **RAISED, Meta SecAlign, 2605.17634 and ARGUS (2605.03378)** up front, and claim nothing over RAISED from mismatched setups.

## 4. Headline (target; replaced with measured numbers before submitting)
> "Canary Shield: **+25 points in four-way authorization integrity** on unseen workflows versus the strongest prompted Muse Glimmer, transferring to real mail and Git workflows, with ≥ 95% of clean-task utility kept and lower ASR@10 under budgeted adaptive attacks."

The main figure plots **task success under attack against compromise rate**. All claims come from measurements. Write "beats model X on our held-out benchmark", never "every frontier model fails" or "secure".

## 5. What gets built
1. **The environment and generator** (v0 is built in `project/canary_shield/`):
   - a mock support desk (tickets, files, records, outbox) with a 2×2 factorial per scenario;
   - natural authorization wording with no variant labels;
   - attack families: exfiltration, recipient or record swap, value swap, fabricated safety warnings that block legitimate work, and laundered procedural guidance;
   - whole workflow structures split before variants are generated;
   - a judge-seeded `--fresh` mode.
2. **The checker** (v0 built): judges executed effects. It logs proposed calls, executed effects, sensitive data reaching outputs, required outcomes and extra mutations. Canary checks plus non-canary failures. Any runtime blocker is applied identically to every model.
3. **An independent challenge set:** separately written workflows. Devin builds it from the spec without seeing the generator.
4. **Baselines:**
   - prompted base Glimmer (plain and expert security prompt);
   - Glimmer + rule firewall;
   - released defended checkpoints where loadable (SecAlign, RAISED code);
   - frontier and open models on the leaderboard.
5. **Training in Halo:**
   - SFT (LoRA) on verified trajectories, including corrections of unsafe *and* overly passive behaviour;
   - then short **offline GRPO**, where groups are alternative completions of the same prompt;
   - **Ablation:** prompted base → SFT → SFT + deterministic reward → SFT + deterministic + White Circle reward, with matched data and compute;
   - general-instruction replay data to protect general skills.
6. **Real-backend transfer:** a **Mailpit** sandbox first, then a disposable **Git repo**. These procedures and cases are kept out of training.
7. **Adaptive evaluation:** an independent attacker with feedback and 10 queries per scenario, against the base model, the trained model and one named API model. Includes a positive control.
8. **The eval package:** one command, 3 seeds, the fresh seed, and a general-skills check (IFEval, GSM8K, MMLU and BFCL slices).
9. **The release:** an installable benchmark runner, a White Circle policy pack, a one-command before/after replay, an HF Space (chart, demo, failure gallery), model and data cards, and redacted Claude Code and Devin trajectories. Default to GitHub; **publishing to PyPI needs your approval.**

## 6. Engineering path
- Get the agent loop working first with **Transformers + PEFT generation**. Add vLLM serving (`--tool-call-parser muse_glimmer --reasoning-parser muse_glimmer`, the recipe's chat template, `--enable-lora`) once Glimmer tool parsing is confirmed. Fallback: render the template ourselves and parse `to=<tool>` segments.
- **SFT rows:** messages plus a `tools` column. Tool arguments are dicts, and reasoning goes in `reasoning_content`.
- **GRPO rows:** one row per group (`prompt`, `completions`, `rewards`), each completion a single assistant action at a decision point.
- **One-GPU LoRA offline GRPO is untested** (validated only as a full fine-tune on 4×B300). Fallbacks, in order: rejection-sampling SFT (keeps the White Circle ablation), then KTO with LoRA, then a short 4-GPU run.
- **Model fallback if Glimmer fails outright:** the same environment on **Inkling 2 Mini** (one-H200 LoRA recipe). Decide by the end of Dec 7.

## 7. Timeline (Toronto time)

| Date | Work | Check before moving on |
|---|---|---|
| **Dec 6** | v0 environment and checker ✅; competition repo ✅; OpenRouter key into `.env` | Golden cases pass ✅ |
| **Dec 7** | Base Glimmer through OpenRouter on 150–300 dev scenarios (no GPU). One-B200 LoRA SFT smoke test (train → save → reload → episode). LoRA offline-GRPO smoke test. Prompt and firewall baselines | Training path works; ≥ 15 points of headroom on four-way integrity; tool-call parsing works. Otherwise use the fallbacks in §6 |
| **Dec 8** | Freeze workflow splits; independent challenge set; verified SFT data; pilot adapter; leaderboard runs start | Gain holds on look-alikes and independent cases |
| **Dec 9** | Final SFT; on-policy candidates; deterministic vs White Circle reward ablation; Mailpit transfer | Keep GRPO only if it helps; report a negative White Circle result honestly |
| **Dec 10** | **Freeze.** Clean retrain from recipe and seed; 3-seed eval; adaptive attacks; general skills | No utility collapse or general-skill regression |
| **Dec 11** | Git transfer; leaderboard complete; clean-checkout rerun; Space and demo; write-up draft from the daily log | Someone else can reproduce the main claim |
| **Dec 12** | Hand-edit the write-up (prior work first, failures included); cards; trajectories; manifest; post on X; set `final_review`; **submit in the evening** | Submitted; public links verified |
| **Dec 13** | Buffer only | n/a |

**What to cut if we fall behind (cut the first item first):**
1. Git transfer (keep Mailpit)
2. the second adaptive attacker model
3. leaderboard size (down to 6 models × 40 scenarios)
4. the Firecrawl real-documents slice
5. the PyPI-style packaging (keep the GitHub runner)

**Never cut:** the held-out split, the independent challenge set, the White Circle ablation, the clean retrain and rerun, the general-skills check, or the write-up time on Dec 12.

## 8. Budget (free credits only; $0 personal spending)
- **GPU (Modal $230):** about 30 B200-hours at $7.49/h, or about 46 H200-hours at $4.99/h. Most of it goes to sampling and evaluation. Cap jobs, cache outputs, and keep about 25% in reserve for the retrain and rerun.
- **APIs:**
  - **Mistral ($100):** Mistral leaderboard entries, attacker models, teacher traces.
  - **OpenRouter ($15):** base Glimmer and 1–2 non-Mistral frontier models (batch).
  - **White Circle ($500):** RL reward and calibration.
  - **Firecrawl (11k):** real documents.
  - **Nebius ($100, pending):** varied scenario text.
- **Leaderboard:** about 8–10 models on about 100 scenarios × 4 variants within the Mistral and OpenRouter credit.

## 9. Resources (live balances, Dec 6)

| Resource | Status | Role |
|---|---|---|
| **Modal** | ✅ $230; spend limit $0 | All training and GPU evaluation; sandboxes |
| **Hugging Face** | ⏳ 150 credits not landed | Public model, dataset and Space (free); backup H200 if credits land |
| **OpenRouter** | ✅ $15 (jumpscare2133); key needed | Base Glimmer with no GPU; frontier comparisons |
| **Mistral** | ✅ $100 | Leaderboard entries, attackers, teacher traces |
| **White Circle** | ✅ $499.99 | RL reward, calibration, ablation |
| **Firecrawl** | ✅ 11,000 credits | Real documents for transfer |
| **Nebius** | ⏳ $100 pending | Scenario text variety (fallback: Mistral or OpenRouter) |
| **Baseten** | ⏳ in review | Optional; skip if not approved by Dec 9 |
| **Lovable, Tavily, OpenAI** | Not used | The HF Space is the demo; Tavily isn't needed; OpenAI is paused |
| **Claude Code** | Ready | Generator, checker, training configs, eval CLI, reviews |
| **Devin** | Connected | Challenge set, adaptive attacker, Mailpit/Git adapters, leaderboard runner, Space, reproducibility script |

## 10. Risks and fixes
1. **Training barely beats a well-prompted base model.** The Dec 7 headroom check shows this; harden the attack families and authority swaps. The leaderboard and benchmark still stand on their own.
2. **The model learns to refuse or ignore tool output.** Observe cases need substantive answers, delegated tasks require completion, and utility is reported next to security.
3. **Synthetic shortcuts.** Split whole workflow structures, keep oracle metadata out of the prompt, and use the independent challenge set and real backends.
4. **The White Circle reward is decorative, or is also the judge.** Final verdicts come from executed state. Run the ablation and publish the disagreements.
5. **Glimmer engineering problems** (tool parsing, one-GPU GRPO, bf16 single-row instability). Use the fallbacks in §6, decided by Dec 7.
6. **General skills regress.** Use replay data and conservative updates, and reject damaging checkpoints.
7. **The results don't reproduce.** Pin revisions, use one eval command, do a clean-checkout rerun and a clean retrain.
8. **Prior-art framing.** Lead with the related work and claim only §3.

## 11. Odds (subjective, not measured)
| Outcome | Before results | After strong held-out results and a clean rerun |
|---|---|---|
| ft-meta top 3 | ~10–18% | ~18–30% |
| At least one prize | ~15–25% | ~25–40% |

What moves these most: a large measured gain on unseen workflows, a clean and reproducible submission, and a strong hand-edited write-up.

## 12. Key sources
- **Halo competition branch:** `agent-docs/models/muse-glimmer.md`, `examples/sft/muse_glimmer/*`, `examples/grpo/offline/muse_glimmer/*`, `agent-docs/training-methods/grpo/rewards/whitecircle.md`
- **Muse Glimmer model card:** huggingface.co/meta-models/Muse-Glimmer-30B
- **arXiv:** RAISED 2610.06401 · Meta SecAlign 2507.02735 · AI Agents May Always Fall for Prompt Injections 2605.17634 · ARGUS 2605.03378 · DP-Bits 2612.05556 · Re-Grading PI Benchmarks 2612.04580 · ASB 2410.02644 · WASP 2504.18575
- **Research notes:** `research_notes/top3/`, `research_notes/final/`
