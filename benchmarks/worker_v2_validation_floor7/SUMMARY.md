# Worker V2 Validation — floor 7

`MELON_PHASE_HIRE_FLOOR = 7` was evaluated once against frozen Baseline V4 on
virgin seeds 9000–9049, both seats, with 12 processes. The 100 games took
71.1763603 seconds. Telemetry and diagnostic replay were off; no other floor
was run.

| Metric | Result |
|---|---:|
| Paired mean | +$8,508.24 |
| Trimmed mean | +$8,505.38 |
| Paired median | +$8,436.25 |
| LCB95 | +$8,107.84 |
| Positive / negative / neutral seeds | 50 / 0 / 0 |
| Win rate | 93.00% |
| P0 / P1 win rate | 94.00% / 92.00% |
| Worst / best paired seed | +$5,323.50 / +$11,830.50 |

All pre-registered conditions pass. Validation paired mean is essentially the
same as TRAIN25 (+$8,470.08), with no observed degradation. Floor 7 alone is
eligible for Holdout seeds 10000–10099; Holdout was not opened.

Artifacts:

- `floor_7_validation_9000_9049.csv`: 100 raw games.
- `summary.csv`: paired statistics and exact elapsed time.
- `decision.json`: all six promotion-to-Holdout criteria.
