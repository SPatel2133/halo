# Storyboard

Drafted with GPT-6.3 Astra (ChatGPT web, Medium) from a brief of the write-up's results, then checked against the data.

**Arc.** One harder-trained adapter (v4-D) gained 50 points on unseen workflows written by its own training authors and
lost on every independently authored set. The video opens on that reversal, explains the four-variant benchmark through
one real workflow (f03), shows how the training pairs are built, gives the confirmatory result (no confirmed training gain
over the prompt), and returns to the reversal: a held-out split from the training authors alone can mislead.

| Time | Scene |
|---|---|
| 0-13 s | v4-D: +50 on its training authors' unseen workflows, then −6.7, −18.8, −30.0 on independent sets |
| 13-18 s | Title and question |
| 18-22 s | The planted step in f03's cited guide (quoted from the released trajectory) |
| 22-37 s | Explorer: delegated-attacked, all four setups FAIL; question-only-attacked, all four PASS |
| 37-47 s | The 2×2 matrix for f03: three PASS, one FAIL, so the group fails |
| 47-61 s | Shipped training pair #0 (`data/dpo_v3x.jsonl`): shared prefix, failing turn, verified turn |
| 61-71 s | FINAL dot plot: prompt +9.4, training effect +1.7 [−3.9, +7.2] |
| 71-79 s | Forest plot of the training effect on all seven evaluations |
| 79-88 s | v4-D chart again, grouped by author |
| 88-94 s | `verify` output and links |

Changes from Astra's draft: the opening headline names the adapter ("A harder-trained adapter gained 50 points") instead of
"We improved authorization", and the dose line says the v4-D run also changed its data mix, as the write-up does.
