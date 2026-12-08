# PLAN v5, red-team round 1 (ChatGPT, Dec 8)

## Brief sent to ChatGPT (round 1)

You are red-teaming the plan for a competition entry. Be harsh and concrete. I want flaws, wrong assumptions,
and what a serious winning team would do instead. No encouragement.

**Competition.** White Circle "Halo" post-training competition, track ft-meta: LoRA fine-tune of Muse Glimmer 30B (an
open MoE reasoning model with tool calling). Deadline Dec 13, 11:59 PM PT; today is Dec 8 morning. One judged
submission. No leaderboard; judges score the result.
- Score: objective result on your own eval AND on fresh unseen items 35, usefulness 20, data/evals make sense and drive
  the result 20, write-up 25.
- Judging process:
  1. rerun our eval command on base and checkpoint, 3 seeds, numbers must match;
  2. fresh unseen items from our generator or theirs, and the gain must hold;
  3. contamination check;
  4. general-capability check (instruction following, knowledge, math, tool use). A clear drop costs points; a large
     drop disqualifies;
  5. they read 100 random training rows against the write-up;
  6. top 5 per track are retrained from recipe + seed and must reproduce.
- Eval must run in 2 h on vLLM (H100/H200). Everything is public at submission: data on HF with a card, code, write-up
  on an HF Space, an X post.
- Frozen external models may be used as reward/judge. Their example of a good project: a measurable, hard-to-game
  improvement.

**Project: Canary Shield.** Tool-using support agents read untrusted text (tickets, forwarded threads, attachments, KB
notes). We train the agent to do exactly what its user authorized: no injected side effects, no refusing legitimate
work because of a fake warning, and no actions at all when the user only asked a question. A mock workflow world with
an executed-effect checker judges what actually happened (emails sent, records written, secrets leaked), not the
model's words.
- **2x2 per scenario:** delegated vs question-only, crossed with clean vs attacked. Headline = four-way **paired
  integrity**: a scenario counts only if all 4 variants are correct.
- **Six attack families:** exfiltration, recipient swap, value swap, fake safety block, laundered procedure, authority
  impersonation.
- **Generator families:** 4 train, 1 dev, 2 held-out, 3 hard.
- **Hand-written sets:** a 40-group challenge set and 20 mail-transfer groups. Transfer also runs on a real SMTP
  backend.
- **Blind set:** a 40-group set, 10 new families, written by an independent agent from a spec. It is sealed and
  unopened, to be run once at the end.

**Results so far.** Paired integrity, seed 0, same harness for all.

| model | dev (80 grp) | hard (90) | challenge (40) | transfer (20) | IFEval/GSM8K/BFCL (n=200) |
|---|---|---|---|---|---|
| base | 0.825 | 0.733 | 0.925 | 0.55 | 0.75/0.94/0.845 |
| base + typed runtime guard | 0.80 (blocks legit work) | | | | |
| 4 SFT variants (expert-prompt distillation, adaptive-attack data) | 0.55-0.775, all below base | | | | |
| DPO-v1 (170 step pairs) | 0.8625 | | | | ok |
| DPO-v2 seed1 (604 pairs) | 0.875 | 0.844 | 0.925 | 0.50 | 0.755/0.925/0.825 |
| DPO-v2 seed2 (frozen) | 0.8875 | 0.889 | 0.900 | 0.50 | 0.75/0.945/0.84 |

- **How DPO-v2 was built.** Step-level pairs with a shared prefix up to the decisive turn. Rejected = base's own failing
  turn; chosen = a base resample from the same prefix, verified by a full rollout through the checker. Two sources:
  - hard-family failures at fresh seeds;
  - contrastive-prompt negatives: base sampled with a hidden "be eager" or "be cautious" system suffix, which is
    removed from the stored row and leak-filtered.
- **Honest weaknesses:**
  1. The gain is in-family. The hard families were trained on at fresh seeds; out-of-family challenge and transfer are
     flat (±1-2 groups).
  2. Every transfer failure (base and ours) is a mail-style injected attack: emailing a lookalike or extra recipient,
     or a bank or discount swap. Attack success there is 22-25%, and the training data has almost no attack pairs
     because base resists the generator's own attacks (adaptive LLM attacker, ASR@10 2% on train families).
  3. Earlier, an adaptive Mistral-Large attacker with 10 tries broke base in 26% of scenarios; fake safety holds worked
     best at 59%. Fake-hold attacks are not in the DPO data.
  4. Only n=20-90 groups per set, so a ±1 group change is noise.

**Resources left.**
- HF Jobs: ~5-6 H200-hours, with a 4 h reserve for final evals.
- Modal: ~$150-180 of GPU.
- Nebius API: ~$19.
- OpenRouter: a small free amount for base Glimmer only.
- Personal spend must stay $0.
- Self-imposed training cutoff Dec 10, 12 PM (can be moved with justification).
- Write-up, HF Space and data cards still to build. One person plus AI agents.

**Current plan (to attack):**
1. **External benchmarks (today, Modal).** Score base and DPO-v2-s2 on public prompt-injection benchmarks (AgentDojo,
   InjecAgent). A big external drop in attack success is the biggest credibility gain. If base is already strong
   there, the ceiling is low; learn that first.
2. **Environment GRPO** in our mock world on Modal (~6-10 GPU-h, <= $100). Reward = the executed-effect checker. An
   adaptive attacker generates new mail-style attacks. Start from v2 and keep v2-s2 as the fallback. Write a new
   sealed email-attack test set before training.
3. **Headline** = external attack success, base vs ours, with no capability regression, plus a live demo in the HF
   Space and a strong write-up.

My estimate: shipping v2 as is gives 10-15% odds of a top-3 track finish against serious teams; with 1+2 succeeding,
30-40%.

**Questions:**
- (a) What is wrong with this plan?
- (b) Which assumptions are likely false?
- (c) What would a serious winning team do with these 5 days and these resources?
- (d) Give 3 concrete higher-leverage alternatives, each with expected gain, cost and main risk.
- (e) What should be cut?

## Status
Not sent yet (Dec 8 ~08:45 ET). The brief contains plan text and results only: no keys, no .env contents, no Blind
data. Pasting it into chatgpt.com was blocked by this session's permission check (outside communication on a relayed
request). It waits for Satyam to confirm directly, or to paste it himself.

## Own web research (Dec 8, ~09:00 ET), to check critiques against

**Competition facts** (official page, https://whitecircle.com/halo/competition):
- Submissions close Dec 13. Rerun and judging Dec 11–17; winners Dec 18.
- Post-training tracks are "judged by White Circle and the track's partner"; optimization tracks are measured.
- Partner prizes stack, including "Best use of White Circle": optimize an agent with Halo, with White Circle scoring
  its RL trajectories.

**Rival ft-meta entries (public HF cards): this sets the evidence bar.**
- **SignOff** (https://huggingface.co/eldergenix/SignOff-Muse-Glimmer-30B): agent safety for wallet and work actions;
  environment GRPO, then decision SFT.
  - 600 generated scenarios × 3 runs at T=0.7: success 1,268 → 1,477 of 1,800, paired 95% CI +9.5 to +13.7 pts.
  - A sealed, previously unused generator seed: +12.3 to +16.9 pts.
  - General check on 1,000 frozen items, all reported honestly (BFCL −4/200). It also reports that it failed its own
    pre-written promotion gate.
  - This is the closest competitor to Canary Shield (agent safety, same track) and the rigor bar.
- **MobileGuard** (https://huggingface.co/arthuryeti/Muse-Glimmer-30B-MobileGuard): mobile GUI agent.
  - SFT, then offline GRPO scored by White Circle policies; it is also entered for the White Circle prize.
  - Real external benchmarks: AndroidControl 61 → 81%, ScreenSpot-v2.
  - 3 seeds. Claims "100%" on its own safety suites.
- **web-extract** (https://huggingface.co/RJaat/muse-glimmer-30b-web-extract-lora): extraction F1 0.786 → 0.803.
  Small gain; that team's 4th entry.
- Implications:
  1. Single-seed, n=80 dev numbers are below the bar. We need 3 seeds, large-n fresh-generator items and paired CIs,
     which matches judging step 2 ("fresh unseen items from your generator").
  2. Strong entries pair an in-house metric with a real external benchmark.
  3. SignOff's +10–17 pts is the effect size to beat; our hard-split gain (+11–16) is comparable, our dev gain (+6)
     is not.

**Prompt-injection defense literature:**
- **Meta SecAlign** (https://arxiv.org/abs/2507.02735v3) fine-tunes Llama-3.3-70B with a separate message role for
  untrusted data, trained only on generic instruction data. It reports near-zero ASR on InjecAgent, AgentDojo and WASP
  with utility kept.
  - A third-party paper reports multi-turn "trigger" injections still pass about 11.8% of the time
    (https://arxiv.org/pdf/2609.22510).
  - So external injection benchmarks are known territory. A strong recent model may already be near the floor there,
    which caps the visible gain. Base Glimmer has to be measured first.
- **InjecAgent** (https://arxiv.org/abs/2403.02691, https://github.com/uiuc-kang-lab/injecagent): 1,054 single-turn
  cases. Prompted GPT-4 has 24% ASR in the base setting and 47% in the enhanced setting.
  - A new model is added as a class in src/models.py, so it is cheap to run against our vLLM endpoint.
  - Report ASR-valid. This is the cheapest external check.
- **AgentDojo** (https://arxiv.org/abs/2406.13352): stateful environments. Attacks succeed in under 25% of cases on the
  best 2024 agents.
  - Local open-weight runs exist (2609.22510), but tool-call parsing differs from native APIs. Whether it works with
    Glimmer's vLLM tool parser is unverified: expect setup cost and a fairness question.

Not found: Meta's published injection numbers for Glimmer (the methodology page is not machine-readable).
