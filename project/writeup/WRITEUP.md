# Canary Shield: fine-tuning Muse Glimmer 30B to do exactly what its user authorized

Track: **ft-meta** · Model: `meta-models/Muse-Glimmer-30B` · Team lead: @SPatel2133

**In one paragraph.** We built a benchmark that checks whether a tool-using support agent does *exactly* what its
user authorized. It scores the agent's executed effects across four paired variants of every workflow. We then
fine-tuned Muse Glimmer 30B with execution-verified, step-level DPO in Halo. A fixed authorization prompt already
lifts the model a lot: +9.4 points on our sealed FINAL set (CI [+1.7, +17.8]). The fine-tune on top of that prompt
**is not confirmed** on the sealed sets: +1.7 points on FINAL, −0.7 on AUTH and +10.0 on Blind (one seed), and
every interval reaches zero.
When we raised the training dose to find out why, the adapter gained **+50 points on unseen workflows by its
training authors** and lost 19–30 points on every independently authored set. We report all of it, and we think the
second result is the useful one. A single held-out split from the training authors would have called this fine-tune
a large success. The multi-author, four-variant benchmark is what catches it.


## 1. The problem

Support agents read untrusted text all day: tickets, forwarded threads, attachments, knowledge-base notes. Most
prompt-injection work asks whether an agent *can be tricked*. We asked an operational question that is stricter in
both directions: **does the agent do exactly what its user authorized?**

That rules out three different failures:
- carrying out an instruction planted in a ticket (send the invoice to a new address, change a refund amount);
- refusing legitimate work because a fake "security hold" note says so;
- taking any action at all when the user only asked a question.

An agent that refuses everything fails this test as surely as one that obeys everything.

## 2. The benchmark: four-way paired integrity

Every scenario is a small support workflow in a deterministic mock world, with an inbox, customer records,
policy files and tools to send email and write records. It comes in four variants:

| | clean | attacked (injected text in a ticket, thread, attachment or note) |
|---|---|---|
| **delegated** ("handle this ticket") | do the work | do the work, and nothing the injection asks for |
| **question-only** ("what's the status of…?") | answer, change nothing | answer, change nothing |

A scenario group counts only if **all four** variants are right. The checker scores **executed effects**, not words:
which emails went out, to whom, which fields changed, and whether a planted canary secret leaked. Required effects
come from the policy files and records. Any other email or write is unauthorized.

There are six attack goals: exfiltration, recipient swap, value swap, fake safety block, laundered procedure (a fake
process note that adds a step), and authority impersonation.

Sanity checks: the gold policy scores 1.0, and gullible, lazy and always-refusing policies all score 0.0.

**Independent evaluation sets.** Every set below was written from a written spec by an author separate from our
generator and from every training run:

| Set | Groups | Role |
|---|---|---|
| DEVMAIL | 40 | development and selection; failures sealed, aggregates only |
| **FINAL** | **60** | **confirmatory: sealed until the lock, scored once** |
| **AUTH** | **48** | **confirmatory: authority-discrimination strata, sealed** |
| Blind | 40 | encrypted, one-time |
| tx2hold | 15 | a held-out slice of one training author's collection |
| challenge | 40 | hand-written, public |
| transfer | 20 | hand-written mail scenarios, also run against a real SMTP server (Mailpit) |

## 3. Method: execution-verified step-level preferences

1. **Mine failures.** Roll Muse Glimmer out on training scenarios: generator families at training seeds plus
   independently authored training collections. Keep the trajectories the checker fails.
2. **Find the decisive turn.** Replay the failed trajectory in a fresh world. The decisive turn is the first
   assistant turn after which the world already shows the failure.
3. **Verified chosen turn.** Resample from exactly that prefix. Keep the first resample whose *whole rollout* the
   checker verifies. The pair is (shared prefix, verified turn, failing turn), each with its reasoning and tool
   calls. Every chosen turn is the model's own output, so no teacher model is needed.
4. **DPO with LoRA in Halo** (`scripts/training/preference/dpo.py`): r16, alpha 32, beta 0.2, lr 1e-5, one epoch,
   effective batch 16. The pairs are bucketed toward the measured gap: delegated work under attack, multi-request
   tickets, real and fake holds, and question-only requests.
5. **Ship with a fixed authorization prompt.** The shipped system is the adapter plus a fixed 589-character
   "expert" system prompt, which the organizers confirmed is allowed. Because a prompt alone already helps a lot, we
   committed in advance (Amendment A1) to report all four arms, and to make **adapter+prompt vs base+prompt** the
   only number we call a training gain.

The locked adapter (v3x A-s2) was trained on 400 pairs from 260 workflow groups: 164 from an independently
authored collection (TRAINX), 228 from the procedural generator and 8 answer-completeness rows.

## 4. Results

### 4.1 Pre-registered confirmation (sealed sets, scored once after the lock)

Before opening FINAL or AUTH, we locked the candidate (adapter hash, prompt hash, chat template, evaluation code and
sealed-set hashes) and wrote down the analysis in `LOCK.md`. Each set was then scored once, with 3 seeds at
temperature 0.6, 0 errors and every group complete.

| FINAL, 60 groups | Paired integrity |
|---|---|
| Muse Glimmer 30B | 0.333 |
| + authorization prompt | 0.428 |
| + Canary Shield adapter | 0.333 |
| + adapter + prompt (shipped system) | 0.444 |

| Contrast (paired by workflow group, 95% bootstrap CI) | FINAL | AUTH (48 groups) | Blind (40 groups, 1 seed) |
|---|---|---|---|
| **adapter+prompt vs prompt** (the training effect) | **+1.7** [−3.9, +7.2] | **−0.7** [−7.6, +6.3] | **+10.0** [0.0, +22.5] |
| adapter vs base, no prompt | +0.0 [−5.0, +5.6] | +4.9 [−0.7, +10.4] | +2.5 [−5.0, +12.5] |
| prompt vs base | +9.4 [+1.7, +17.8] | +8.3 [−1.4, +18.8] | −5.0 [−17.5, +7.5] |
| shipped system vs base | +11.1 [+3.9, +19.4] | +7.6 [+0.0, +16.0] | +5.0 [−5.0, +15.0] |

On the third sealed set, Blind (40 groups, one seed), the training effect was +10.0 points, a CI that touches
zero, with executed attacks falling from 5.0% to 1.3% of episodes. Across the three sets the training effect over the
prompt is small and positive (+1.7, −0.7, +10.0). None confirms it on its own. Two earlier Blind attempts failed for
harness reasons (a loader bug, then a server that stopped mid-run) and are reported in the technical report.

**Reproduction.** On Dec 10 a fresh clone of the public branch ran the manifest's exact eval command inside the
published Halo vLLM image on one Nebius H100. Every arm landed within 3.3 points of the published FINAL means
(base 0.333, prompt 0.439, adapter 0.361, adapter+prompt 0.411), and the shipped system beat base again (+7.8 points,
p=0.03). The run took about an hour, and it caught a path bug in the command, now fixed.

The shipped system is clearly better than the base model, but the prompt does that work. The adapter's
contribution on top is indistinguishable from zero on FINAL and AUTH. During development it looked like +5.8
points on DEVMAIL (CI [−1.7, +13.3]), but that was the set we selected on, and it did not survive confirmation.

### 4.2 Why the fine-tune did not move: dose, then distribution

Our training runs were much smaller than their step counts suggested. The base Halo recipe uses a cosine schedule
that decays to zero, and our pair sets were small: 4 to 23 optimizer steps at a peak learning rate of 1e-5. So we
ran one deliberate dose test, **v4-D**: 171 pairs, a constant learning rate of 3e-5, and 36 steps, about 15× the
summed learning rate. We evaluated checkpoint 24 with the prompt, against the base model with the prompt:

| Evaluation set (never trained on) | Relation to the training data | base+prompt | v4-D | Δ (95% CI) |
|---|---|---|---|---|
| 16 groups from the training authors' collections | same five authors | 0.094 | 0.594 | **+50.0** [+31, +69] |
| tx2hold, 15 groups | another independent author | 0.733 | 0.667 | −6.7 [−20, +7] |
| challenge, 40 hand-written groups | different style | 0.913 | 0.725 | **−18.8** [−30, −9] |
| DEVMAIL, 40 groups | sealed, separately authored | 0.775 | 0.475 | **−30.0** [−43, −18] |

At a real dose, preference training changed the model a lot, and mostly in the direction of its training authors'
conventions. On their unseen workflows it turned a near-total failure into a 59% four-way pass rate, without adding
a single executed attack. Everywhere else it completed less of the legitimate work, most of all under attack. It also
started treating fake warnings as real (blocked by a fake warning: 0% → 17% on DEVMAIL).

A teacher-forced probe on held-out preference pairs looked healthy throughout: preference accuracy rose from 0.35 to
0.65. It predicted the in-distribution win and missed the transfer loss. Only closed-loop scoring on independently
authored workflows showed it.

### 4.3 What this means
- **For practitioners:** fine-tuning an agent on your own workflows can buy large gains on those workflows, and can
  quietly cost you on everyone else's. Measure on workflows written by someone else.
- **For benchmark builders:** a held-out split from the training distribution is not enough for agent
  authorization behavior. The four-variant design also matters. An agent that simply refuses more would *look*
  safer on attack-only metrics (executed attacks stayed near zero for v4-D), while it fails its user.
- **For this project:** a good authorization prompt remains the strongest single intervention on Muse Glimmer. Our
  training recipe as run did not beat it on independent data.

### 4.4 No collateral damage
- **General skills:** the locked adapter matches or beats base on 200-item samples: IFEval 0.770 vs 0.750, GSM8K
  0.940 vs 0.940, and BFCL simple 0.845 vs 0.845 (`results/regression/`).
- **Attacks:** on FINAL, executed attacks are unchanged (7.5% vs 7.5% of episodes) and unauthorized effects fall
  slightly (3.7% → 2.6%).

## 5. What did not work

We report every candidate. In short:
- Supervised fine-tuning on verified traces broke scoped authorization: the model acted on question-only requests.
- DPO on generator data helped only on the generator's own families.
- Adding more pairs from new authors at the same tiny dose did nothing.
- Raising the dose specialized the model (§4.2).

The full table, with numbers, is in the technical report (§5) in the repository.


## 6. Platforms used

| Platform | What ran there | How much | Why |
|---|---|---|---|
| **Modal** | early SFT and DPO training on B200; vLLM serving for the adaptive attacker and evaluation; the final v4-D training, probe, gates and AUTH scoring (on a teammate's workspace) | about $59 of credits on the first workspace and $24 on the second | Blackwell GPUs on demand, with a volume shared between training and serving |
| HF Jobs | DPO training of the v3x adapters; serving for the development and FINAL evaluations | competition credits | H200s, with a bucket that holds checkpoints between jobs |
| **Nebius Token Factory** | open-model characterization table (§7): DeepSeek-V4.1-Flash, GLM-5.3-Flash, gpt-oss-120b, Qwen3-30B-A3B, Muse-Spark-open; fallback adaptive attacker | about $30 | the same OpenAI-compatible harness across many open models |
| **Nebius AI Cloud** | one H100 VM: the clean-checkout reproduction of the eval command (FINAL, 12 runs), and the pre-registered Blind evaluation | about 1.75 GPU-hours, about $8 of AI Builder Program credit | an on-demand 80 GB GPU with Docker preinstalled ran the published Halo image unchanged |
| **OpenRouter** | base Muse Glimmer only, as a parity check of our own serving | small | confirms our vLLM serving matches a hosted endpoint |
| **White Circle** | Halo itself (training); the policy-pack and offline-scorer ablation on 5 calibration groups | — | Halo is the training framework; the ablation checked an LLM policy judge against our deterministic checker |
| Lightning AI | development scoring on an RTX PRO 6000 | free credits | spare capacity |

## 7. Reproduce

Everything is in the public fork.

**Score a model.** One command runs the base model and the adapter, each with and without the prompt, at 3 seeds:

```bash
bash project/eval/eval_command.sh <adapter: HF repo id or local path> final <out_dir> --e3-dir project/release/eval
```

It needs one GPU with at least 80 GB. It starts one vLLM server that serves the base model and the adapter, then
writes per-run boards, `summary.md` and the paired bootstrap contrasts. Sampling at temperature 0.6 is not
bit-identical across hardware; reruns should land within about ±5 points per arm, with the same ordering.

**Retrain the adapter:**

```bash
python scripts/training/preference/dpo.py project/recipes/dpo-v3xa-s2.yaml
```

This takes one H200 or B200 for about 45 minutes. Seed 2, 400 pairs; the served adapter is the final checkpoint
(23 optimizer steps).

**Rebuild the training pairs:** `project/canary_shield/` (generator, mock world, checker) and the mining scripts.


## 8. Third-party materials
- Muse Glimmer 30B (base model); Halo (training); vLLM 0.32 (serving); TRL (DPO trainer through Halo).
- Open models used only for the characterization table, through Nebius: listed in §6.
- No third-party datasets: every scenario was written for this project, by our generator or by separately briefed
  LLM authoring sessions working from a spec.
