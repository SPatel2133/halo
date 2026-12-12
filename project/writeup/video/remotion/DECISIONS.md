# Review log

Studio-style review pass (one still every 0.5 s of the master, findings by timecode, severity 1 = must fix,
2 = should fix, 3 = note). Done in Claude Code, no other model. Max three rounds.

## Round 1 (v4 master, 94 s)

| # | Time | Expected | Actual | Sev |
|---|------|----------|--------|-----|
| 1 | 24.5–29.0 | all four unauthorized writes visible | zoom 1.55 crops the base and shipped columns, so two of the four pink marks sit off-frame | 1 |
| 2 | 24.5–36.5 | screenshot sits inside the black frame | zoom pushes the light screenshot edge to edge, a white slab against the black film | 2 |
| 3 | 56.0–56.5 | one headline at a time | old and new serif headlines cross-fade on top of each other for about 3 frames | 1 |
| 4 | 66.3 | one headline at a time | same overlap at the dot-plot headline swap | 1 |
| 5 | 79.0 | reprise opens on the same chart as the hook | negative bars draw before the +50 bar, so the callback opens on an unfamiliar chart | 2 |
| 6 | 47–56 | prefix chips readable at 1× | 18 px grey mono chips read as texture | 2 |
| 7 | 26.0, 35.0 | caption arrives over black | caption strip fades in with its background, so footage text shows through for half a second | 3 |
| 8 | 58–61 | pipeline fills the frame | pipeline and arms use the top half only | 3 |

Audio: scene cuts land on the whoosh cues (13, 18, 22, 29, 37, 47, 61, 71, 79, 88 s). The click lands on the
request swap (30.2 s), the alerts on the negative bars (7.5 s), the pink marks (25.1 s) and the FAIL cell (39.5 s).

Fixes for 1–6. 7 and 8 noted, left.

## Round 2 (after fixes 1–6)

Re-checked 22–38 s at 0.5 s and 55–58 s at 0.25 s, plus stills at each fix. All four pink marks now stay in frame
(zoom 1.28), the screenshot keeps a black border, headline swaps leave a 3-frame gap, the reprise opens on the +50
bar like the hook, and the prefix chips read at 1×. No new severity 1–2 findings, so the loop stops here.
Mix: −16.5 LUFS integrated, −1.6 dBFS peak (target −17 to −16 LUFS, under −1 dB).
