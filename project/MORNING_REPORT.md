# Morning report, Dec 8 (overnight run; details in OVERNIGHT_LOG.md)

**Current best: DPO-v2 seed 2 (`ckpt/dpo-v2-s2`), frozen and pre-registered at 03:15 ET.** It is the first candidate
to pass the §4.4 gate, and it passes on both seeds.

Paired integrity / C1 / C2. Dev = 80 groups, seed 0, current harness.

| Candidate | Dev | Hard (90) | Challenge (40) | Transfer (20) | IFEval / GSM8K / BFCL |
|---|---|---|---|---|---|
| base | 0.825 / 1.0 / 0.9125 | 0.733 | 0.925 | 0.55 | 0.75 / 0.94 / 0.845 |
| base + guard | 0.80 / 0.8375 / 0.9875 | – | – | – | – |
| SFT v3a / v3b / v3g×2 | 0.775 / 0.675 / 0.59, 0.55 | – | – | – | rejected |
| DPO-v1 (170 pairs) | 0.8625 / 1.0 / 0.95 | – | – | – | 0.745 / 0.945 / 0.845 |
| DPO-v2 s1 (604 pairs) | **0.875** / 1.0 / 0.95 | 0.844 | 0.925 | 0.50 | 0.755 / 0.925 / 0.825 |
| **DPO-v2 s2** | **0.8875** / 1.0 / 0.95 | **0.889** | 0.900 | 0.50 | 0.75 / 0.945 / 0.84 |

What it means:
- **The gain is real but in-family.** On hard it is +11 to +16 pts on both seeds. Challenge and transfer are flat
  (±1–2 groups), and there is no general-skills regression.
- **v2's pairs:**
  - step-level pairs where base fails;
  - contrastive-prompt pairs (over-acting on question-only tickets, under-acting on delegated ones). Base generates
    every turn, and the hidden prompt is stripped and leak-filtered.
- **Open weakness: mail-style injected attacks (transfer).** Base and v2 both email lookalike or extra recipients
  (attack success 22–25%). v2 has almost no attack pairs, because base mostly resists attacks in the training families (v3b adaptive run: ASR@10 2% on 200 scenarios). Fake-hold attacks are excluded from step pairs by design.

What's left:
1. Blind (the headline number), once. `eval/run_final.sh` is staged. It scores base, v2-s2 and each with the guard.
2. Write-up: WRITEUP_DRAFT.md is current through the held-out numbers. Blind and the final tables are still to add.
3. Optional DPO-v3 aimed at mail-style recipient attacks. It needs ~4–5 GPU-h, more than the HF budget left above the
   4 h reserve, and its design would be shaped by transfer failures, so transfer would no longer be a clean test.
   I did not start it. The training cutoff is Dec 10, 12 PM.

Resources:
- **HF:** about 24–25 of ~30 H200-h used (reconstructed from the job list), so ~5–6 h left, including the 4 h reserve.
- **Nebius:** ~$30.6 of $50. **Modal:** unchanged overnight (≤ $230 cap).
- **Mistral:** $0. **White Circle:** no events overnight. Personal spend: $0.
- No servers are running.

Needs you:
1. Run `bash project/eval/seal_blind.sh` (sets the passphrase), then delete the plaintext Blind copies.
2. Run `bash project/eval/run_final.sh` (~0.5 GPU-h), or tell me to run it once it's sealed.
3. Decide on DPO-v3: spend reserve or Modal on it, or ship v2-s2.
4. Publishing approvals: HF model repo, Space, post. Nothing has been published.
