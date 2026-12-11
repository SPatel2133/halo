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
- By arm: base+prompt 43 correct of 50 (3 checker false passes), adapter+prompt 46 of 50 (2). On this sample the
  leniency does not favour either arm, and the adjudicated difference (+3 answers) is within noise.
- The original checker, scores and hashes are unchanged; this is a sensitivity audit, not a rescoring.
