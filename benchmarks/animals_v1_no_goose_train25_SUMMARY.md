# Animals V1 — complete Goose ablation

Protocol: modular candidate with `ENABLE_GOOSE_BRANCH = False` versus frozen
Baseline V2, seeds 1000–1024, both seats, 12 workers, `TIME_EXPONENT = 2.10`,
normal land behavior, and no telemetry.

| Metric | Result |
|---|---:|
| Paired mean | +$1,915.90 |
| Paired trimmed mean | +$1,989.37 |
| Paired median | +$2,032.50 |
| LCB95 | +$1,052.98 |
| UCB95 | +$2,778.82 |
| Positive / negative / neutral seeds | 22 / 3 / 0 |
| Game win rate | 72.00% |
| Runtime | 39.54 seconds |

The ablation disables Goose purchases, Goose-specific Coop construction, and
pickup / place tasks for new Geese. Generic animal maintenance was not disabled;
it disappears naturally because the normal initial state contains no animals and
the Goose entry path is closed. Crops, alpha, land, hiring, selling, fertilizer
use, Cow, and Sheep logic are unchanged.

The result passes every pre-registered Validation criterion and has a positive
LCB95. The candidate qualifies for Animals Validation seeds 7000–7049, which
were not opened here. Baseline V2 remains champion pending that evaluation.

## Animals Validation

The same fixed candidate was subsequently evaluated on seeds 7000–7049, both
seats, without telemetry. It achieved +$2,667.56 paired mean, +$2,654.28
trimmed mean, +$2,669.00 median, +$2,063.68 LCB95, 46 / 4 / 0 positive /
negative / neutral seeds, and 75.00% game win rate.

Every pre-registered criterion passed. The no-Goose policy is the sole candidate
eligible for Animals Holdout 8000–8099. That Holdout was not opened during the
Validation run, and Baseline V2 remains champion pending it.

## Animals Holdout and promotion

The unchanged candidate completed seeds 8000–8099, both seats, without
telemetry. It achieved +$2,700.01 paired mean, +$2,696.82 trimmed mean,
+$2,440.00 median, +$2,257.97 LCB95, 93 / 7 / 0 positive / negative / neutral
seeds, and 74.50% game win rate.

All promotion criteria passed. The no-Goose policy was frozen as Baseline V3.
`baselines/baseline_v3.py` and `submission.py` are byte-identical with SHA-256
`461B1E6D9D33FFDC04FABC94D2D1B3B78B8D8379938ACF22BF34C3391392B022`.
