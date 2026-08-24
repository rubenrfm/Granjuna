# Baseline V2 vs Baseline V0 — historical descriptive benchmark

This comparison used the contaminated historical seeds 0–99 only to document
cumulative progress. It is not eligible for model selection.

| Metric | Baseline V2 vs V0 |
|---|---:|
| Games | 200 |
| Win rate | 79.00% |
| Win rate as P0 / P1 | 79.00% / 79.00% |
| Mean and paired mean margin | +$2,453.22 |
| Paired median | +$2,089.25 |
| Paired trimmed mean | +$2,411.21 |
| Paired LCB95 | +$2,116.18 |
| Paired P10 | +$902.30 |
| Positive / negative / neutral seeds | 98 / 2 / 0 |
| Mean final money V2 / V0 | $16,524.62 / $14,071.40 |
| Runtime, 12 workers | 141.15 s |

Baseline V2 beats V0 broadly across the historical distribution rather than
through a small number of outliers. These data remain descriptive only.
