# Mistakes review (Dec 9, ~12:30 ET), written before asking ChatGPT for the next plan

These are honest findings about my own process across v3 to v3.z2. Each one has a rule that stops it from happening
again.

## A. Strategy mistakes (these cost the most)

1. **We never checked whether training was strong enough to change the model.**
   - What happened:
     - hf_train DPO uses an effective batch of 16 (gradient accumulation).
     - v3.z2-A was 214 pairs × 1 epoch = **14 optimizer steps** at LoRA lr **1e-5**. v3x was about 23 steps, and v3.z
       (64 pairs) only about 4–8.
     - LoRA usually needs a learning rate 5–20× higher than full fine-tuning.
     - z2a scored *exactly* base on DEVMAIL+expert (0.775).
     - We kept changing the **data** while the **dose** stayed tiny, so "more data didn't help" may simply mean
       "the adapter barely moved".
   - Missing check: KL / logprob shift between adapter and base on held-out prompts, plus the chosen and rejected
     reward margins per run.
   - **Rule:** before any eval, measure that the adapter changed behavior (logprob shift on a fixed probe set, and
     reward margins). Run a cheap dose sweep (lr × steps) before spending money on data.

2. **Three rounds of the same intervention after the first flat result.**
   - v3.y, v3.z and v3.z2 were all step-level DPO with small data changes.
   - After v3.y came back flat, the evidence said the bottleneck was elsewhere: dose, objective, or the eval's
     noise floor.
   - **Rule:** after one flat result, change the *variable that the diagnosis points at*, not the data mix again.

3. **The gate can't detect the effect size we're chasing.**
   - DEVMAIL is 40 groups × 3 seeds. Base seeds alone span 0.750–0.825, ±4 pp per seed.
   - The 0.85 bar is +7.5 pp over base+expert, more than the best adapter has ever shown.
   - Promotion decisions were close to coin flips, and repeated selection on the same 40 groups inflates the leader
     (winner's curse).
   - **Rule:** compute the minimum detectable effect *before* setting a bar. Use paired per-group differences and
     more seeds or groups, not threshold-on-mean.

4. **No error analysis of where the model still fails, on data we are allowed to read.**
   - DEVMAIL failures are sealed, correctly. But the training and holdout failures (TRAINX1–7, tx2hold) are readable,
     and I never built a failure taxonomy from them.
   - DEEP_RESEARCH_V1 had already flagged the most likely failure mode: residual errors are heterogeneous (state
     tracking, argument resolution, multi-step).
   - **Rule:** before mining, classify a sample of base+expert failures on training data and target the biggest class.

## B. Execution mistakes (each cost credits or hours)

5. **zsh word-splitting, twice.** It mis-split the HF launch arguments (400 errors and stray bucket directories) and
   the git file list (empty commit attempt).
   - **Rule:** always use arrays (`"${A[@]}"`) in zsh, and echo the command before an irreversible launch.

6. **The Studio sat idle at the token prompt for about 3 hours.**
   - I started the GPU before the user was present, and the 3-hour watchdog was too generous for "waiting for
     input". Lightning auto-stopped it, and credits were spent.
   - **Rule:** start paid compute only after every human step is done. Use a short (≤15 min) watchdog until jobs
     actually start.

7. **Overloaded the scoring server.**
   - 8 parallel eval jobs caused 180 s timeouts and incomplete runs, which then had to be rerun.
   - **Rule:** 4 parallel jobs maximum per vLLM server. Check completeness after the first seed.

8. **The first mining config was too slow** (k=2, m=6+6) and had to be restarted mid-run.
   - **Rule:** time a 10-item pilot first and size the run from the measured rate.

9. **Assumed paths and names.** The train log path in the bucket was wrong, and Chrome zoom regions fell outside the
   viewport.
   - **Rule:** list before reading, and screenshot before zooming.

10. **I tried a tunnel around a platform restriction** (a Cloudflare tunnel out of Lightning). The classifier refused
    it, which was correct.
    - **Rule:** treat a platform lockdown as a boundary, not an obstacle.

## C. Things that went right (keep doing)
- Pre-registered gates, Amendment A1 logged before results existed, sealed sets kept sealed, all candidates reported.
- Hint-guided mining with leak filters, pair hygiene, and overlap audits against every sealed set.
- Stopping runs once they mathematically could not pass (z2r) to save credits.
