# $0 GPU sources for the next ~48 h (Dec 8, ~22:00 ET)

Need: one GPU with ≥ 80 GB running vLLM + LoRA on Muse Glimmer 30B, for ~6–10 h total. Optionally 4 × ~30 min LoRA
training runs. Rules: no out-of-pocket charges, one account per person, no terms workarounds.

Status:
- Section 1 is checked on live provider pages today (Dec 8).
- The ChatGPT Deep Research run ("GPU sources", Satyam's Chrome) is still running. Its findings go in section 3 once
  each is verified.
- Creating any new account is Satyam's step. I don't sign up for things.

## 1. Verified on live pages

| Option | ≥80 GB on $0? | Amount | Card? | Turnaround | Verdict |
|---|---|---|---|---|---|
| **Lightning AI free plan** ([pricing](https://lightning.ai/pricing)) | **Yes**: "A100, H100, H200 session limit: 4 hours"; 1 GPU per Studio, up to 2 concurrent | "Free credits: 40 monthly" (credit-to-$ value not stated on the page) | "No credit card"; a phone number is asked for (anti-abuse) | Minutes after sign-up | **Best lead.** H200 141 GB is listed at $4.50/hr, H100 80 GB at $5.45/hr. If 1 credit ≈ $1, that's ~8–9 H200-hours: enough to score 2–4 candidates in 4-hour sessions. |
| **HF Jobs / Inference Endpoints** (existing credit, [pricing](https://huggingface.co/pricing)) | Yes: A100 80 GB $2.50/hr (Spaces/Jobs and Endpoints); H200 141 GB $5.00/hr (Endpoints only); no H100 listed | ~$18 left, $12 reserved for the final eval, so ~$6 spare | Already set up | Minutes | **Usable now**: ~2 A100-80GB hours from the spare. Enough to score one candidate on DEVMAIL+expert and the holdout+expert, if we write an HF-Jobs eval wrapper. Never touch the $12 reserve. |
| HF ZeroGPU ([docs](https://huggingface.co/docs/hub/spaces-zerogpu)) | Shared RTX Pro 6000, 48/96 GB | 5 min/day free, 40 min/day on PRO | n/a | n/a | Dead end: minutes per day, Spaces only. |
| Nebius Token Factory LoRA hosting ([models](https://docs.tokenfactory.nebius.com/fine-tuning/models), [deprecation](https://docs.tokenfactory.nebius.com/other-capabilities/deprecation-info)) | n/a | n/a | n/a | n/a | Dead end: the base list for LoRA deployment is only Llama-3.1-8B and Llama-3.3-70B, and the "Mar 2026" notice disabled per-token LoRA serving on Apr 13, 2026. Our Nebius credit still works for the open-model leaderboard (API only). |
| Google Cloud $300 trial ([rules](https://docs.cloud.google.com/free/docs/free-cloud-features)) | **No**: a free-trial account cannot "Add GPUs to your VM instances" or request quota | $300 / 90 days | Required | n/a | Dead end without upgrading to paid billing, which breaks the $0 rule. |
| Modal | n/a | $0 workspace spend limit reached Dec 8, 21:42 | | | Exhausted. Raising the limit would bill the card: no. |
| Azure for Students | A100 quota denied | | | | Dead end (per Satyam). |
| Digital Research Alliance of Canada | H100-80G on Fir, Nibi, Rorqual, Trillium | Free for sponsored accounts | No | Days: needs a faculty sponsor's CCRI and confirmation ([Mila docs](https://docs.mila.quebec/Extra_compute), [McMaster](https://research.mcmaster.ca/free-supercomputing-resources-via-digital-research-alliance-of-canada/)) | Only works if Satyam already has, or can get tonight, a supervisor-sponsored account. Otherwise too slow for the Dec 10 cutoff. |

## 2. Recommendation (as of now)

1. **Lightning AI free plan.** Satyam signs up himself (phone number, no card). Then I run the v3.z scoring in a
   ≤4-hour H200 Studio: vLLM base + LoRA, using our existing `eval/eval.py` over HTTP. First confirm on his account
   what 40 credits buys.
2. **HF spare (~$6 ≈ 2 A100-80GB hours):** fallback. Score the single most likely candidate (v3z A-s2) with
   DEVMAIL+expert ×3 and tx2hold+expert ×3. The $12 reserve stays untouched.
3. **Alliance Canada:** only if a sponsored account already exists.

Mining v3.z2 on TRAINX3–7 needs more GPU hours than any $0 source here provides, beyond a few hours of Lightning
time. Plan around scoring v3.z first. Whether v3.z2 happens depends on what Lightning's credits actually buy.

## 3. Deep Research findings (pending, to be verified before adding)
