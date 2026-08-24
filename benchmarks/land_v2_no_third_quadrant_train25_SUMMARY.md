# Land V2 — third-quadrant ablation

Protocol: modular candidate with `ENABLE_THIRD_QUADRANT = False` versus frozen
Baseline V3, seeds 1000–1024, both seats, 12 workers, alpha 2.10, first expansion
unchanged, no-Goose, and no full telemetry.

| Metric | Result |
|---|---:|
| Paired mean | +$1,713.46 |
| Paired trimmed mean | +$1,710.30 |
| Paired median | +$1,747.50 |
| LCB95 | +$1,486.92 |
| UCB95 | +$1,940.00 |
| Positive / negative / neutral seeds | 25 / 0 / 0 |
| Game win rate | 80.00% |
| Runtime | 47.96 seconds |

Baseline V3 bought the third quadrant in every game on day 15 or 16. Candidate
peak productive tiles averaged 23.50 and never exceeded 27, far below the 50
tiles retained after the first expansion. Candidate MOVE averaged 1,787.82
versus 1,772.46 for the baseline (+0.87%), so movement does not explain the
gain; avoiding the late $2,000 purchase does.

Land V2 passes every pre-registered TRAIN criterion with positive LCB95 and is
the sole candidate eligible for Land Validation seeds 5000–5049. Validation and
Holdout were not opened here; Baseline V3 remains champion pending them.

## Land Validation

The unchanged candidate was subsequently evaluated on seeds 5000–5049, both
seats, without telemetry or diagnostics. It achieved +$1,838.12 paired mean,
+$1,840.22 trimmed mean, +$1,884.25 median, +$1,726.38 LCB95, 50 / 0 / 0
positive / negative / neutral seeds, and 68.00% game win rate. The worst paired
seed was still +$837.50.

Every pre-registered criterion passed. The no-third-quadrant policy is the sole
candidate eligible for Land Holdout 6000–6099. That Holdout was not opened
during Validation, and Baseline V3 remains champion pending it.

## Land Holdout and promotion

The unchanged candidate completed seeds 6000–6099, both seats, without
telemetry or diagnostics. It achieved +$1,866.08 paired mean, +$1,866.85
trimmed mean, +$1,888.75 median, +$1,781.94 LCB95, 100 / 0 / 0 positive /
negative / neutral seeds, and 69.50% game win rate. The worst paired seed was
still +$878.00.

All promotion criteria passed. The no-third-quadrant policy was frozen as
Baseline V4. `baselines/baseline_v4.py` and `submission.py` are byte-identical
with SHA-256
`72CBCEF645736C2A3E3423FF3BC4FC823EB2A32052E97EF391A17DFCC227E2A8`.
