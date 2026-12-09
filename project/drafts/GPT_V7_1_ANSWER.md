# GPT-6.2 Sol High (Codex) — V7.1 re-plan, Dec 9 2:36 PM ET (condensed)
Source: chatgpt.com/local/6b1991a8-aabc-83e9-b95b-054dced261bb (second answer). Inputs were aggregates only.

**Verdict.** Keep c24 as the sole challenger; do not gate c36 (its extra margin is mostly rejected-push-down, and
chosen lp drops below base). Pass → ship c24. Tie → ship v3x A-s2; one v4-R branch (resume c24, 12 steps, lr 3e-5, NLL 0.2,
≤$2) only if a readable pilot shows missed delegated actions AND a fresh 48-group untouched panel is funded (≤$5).
Fail → ship v3x A-s2; spend on eval + reproduction. No second seed for the submission.

**Organizer reply → new frontier = clean-room eval handoff.** Our own image (Halo vLLM base + our deps, pinned digest),
one command runs the full A1 matrix (4 arms × 3 seeds) and prints arm scores, paired contrast, denominators,
timeout/parser-error counts. A teammate-style fresh-pull test on a readable fixture. The image may pin parser/template/
sampler/concurrency for *all* arms, but no runtime authorization filter (that would muddy attribution).
Ship a small labeled public starter split + checker + one full four-variant example; keep FINAL/AUTH/Blind and
near-duplicate families out. run.command: a faithful from-scratch training path for the selected recipe, plus a
separate smoke mode.

**Budget ($21 Modal free, before gate costs):** locked eval (AUTH etc.) $10; image pull, clean-room smoke and
throughput proof $3; reproduction replay or conditional R $4; overflow $4. HF $12 stays for FINAL.
Throughput needed: FINAL 720 units within $12 → ≥323 units/h; AUTH 576 units within $10 → ≥315/h. Measure on readable data.

**Odds (subjective):** now 12–22%. c24 passes → 15–25%. Incumbent ships → 8–15%.
FINAL +10–15 pp with CI > 0 and AUTH/Blind agreeing → 25–40%.
**Most valuable action now:** prove the eval command from a clean pull while the gate runs.

Verification notes (mine): the bucket counts sum to 23 (8+10+1 hold+4), not 22; Codex missed the single hold pair.
The dose-proxy claim (~15× summed LR vs z2a) checks out roughly: 36×3e-5 ≈ 1.05e-3 vs 14×1e-5×~0.5 ≈ 7e-5.
