# Worker V2 Holdout and Baseline V5 promotion

The single pre-selected `MELON_PHASE_HIRE_FLOOR = 7` candidate was evaluated
against frozen Baseline V4 on virgin seeds 10000–10099 in both seats. The 200
games took 145.6778132 seconds with 12 processes. Telemetry and diagnostic
replay were off; no alternative policy was run.

| Metric | Result |
|---|---:|
| Paired mean | +$8,442.77 |
| Trimmed mean | +$8,428.16 |
| Paired median | +$8,333.00 |
| LCB95 | +$8,065.95 |
| Positive / negative / neutral seeds | 100 / 0 / 0 |
| Win rate | 94.00% |
| P0 / P1 win rate | 92.00% / 96.00% |
| Worst / best paired seed | +$2,994.50 / +$15,323.50 |

All six pre-registered conditions pass. Baseline V5 is promoted with floor 7
during days 4–8. The frozen V5 artifact and `submission.py` are byte-identical:

`E404738E4854ECC550C9D0BCBB3EB49F71C36B92BC8A3AE4C7B1A7976124CE55`

Baseline V4 remains preserved with its prior SHA. Holdout will not be reused.

Artifacts:

- `floor_7_holdout_10000_10099.csv`: 200 raw games.
- `summary.csv`: paired statistics and exact elapsed time.
- `decision.json`: all six promotion criteria.
