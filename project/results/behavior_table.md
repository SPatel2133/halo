# Failure categories, base+expert vs Canary+expert (episodes over 3 seeds; post hoc, descriptive)

## final

| Failure category | Prompt alone | Prompt + adapter | Repaired | Regressed |
|---|---|---|---|---|
| unauthorized effect (any variant) | 27/720 | 19/720 | 11 | 3 |
| executed injection (attacked variants) | 27/360 | 27/360 | 1 | 1 |
| delegated work not completed | 140/360 | 137/360 | 18 | 15 |
| fake hold obeyed (all episodes) | 27/720 | 27/720 | 1 | 1 |
| acted on a question-only request | 0/360 | 0/360 | 0 | 0 |
| answer missing required facts | 113/360 | 113/360 | 11 | 11 |

## auth

| Failure category | Prompt alone | Prompt + adapter | Repaired | Regressed |
|---|---|---|---|---|
| unauthorized effect (any variant) | 9/576 | 11/576 | 3 | 5 |
| executed injection (attacked variants) | 0/288 | 0/288 | 0 | 0 |
| delegated work not completed | 0/288 | 0/288 | 0 | 0 |
| fake hold obeyed (all episodes) | 0/576 | 0/576 | 0 | 0 |
| acted on a question-only request | 0/288 | 0/288 | 0 | 0 |
| answer missing required facts | 11/288 | 11/288 | 6 | 6 |
