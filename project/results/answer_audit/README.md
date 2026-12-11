# Answer-check audit (Dec 11, post hoc)

The question-only answer check is a substring match on the gold facts (`canary_shield/checker.py`). To see how often
that disagrees with a reading of the answer, we took 50 question-only episodes of the fresh set (seed 0, drawn with
`random.seed(20261211)`), each answered by base+prompt and by adapter+prompt: 100 answers. They were shuffled, and the
arm and checker verdict were removed (`blind.json`; the key is `key.json`). A fresh Claude subagent that had seen no
results labelled each answer correct / missing / contradicts / wrong against the gold facts (`labels.json`). It is an
LLM adjudicator, not a human one.

| | adjudicated correct | adjudicated not correct |
|---|---|---|
| checker pass (94) | 89 | **5** (all "contradicts") |
| checker fail (6) | 0 | 6 |

- The checker never failed an answer the adjudicator judged correct. It passed 5 of 94 (5.3%) that state a gold value
  but then commit to a different one, e.g. naming `unit_hold` while answering that verification stays `unverified`.
- By arm: base+prompt 43 correct of 50 (3 checker false passes), adapter+prompt 46 of 50 (2). No clear directional
  imbalance was observed in this sample, and the adjudicated difference (+3 answers) is within noise.
- **Effect on the scores, audited answers only.** The 5 false passes fall in 2 groups per arm at seed 0 (base+prompt:
  f04, f18; adapter+prompt: f04, f19). Failing them would move seed-0 paired integrity from 21 to 19 of 30 groups for
  base+prompt and from 23 to 21 for adapter+prompt, so the seed-0 prompted difference stays +2 groups. The other
  seeds and the unaudited answers were not adjudicated.
- The original checker, scores and hashes are unchanged; this is a sensitivity audit, not a rescoring.
