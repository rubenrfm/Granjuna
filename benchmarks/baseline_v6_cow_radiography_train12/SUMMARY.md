# Baseline V6 Cow radiography — reused TRAIN12

Diagnostic only, using the already-open paired telemetry for seeds 14000–14011.
No new seed or policy parameter was opened.

## Cow pipeline

| Metric per game | V5 control | V6 Cow capacity 5 |
|---|---:|---:|
| First purchase day | — | 15.00 |
| First live day | — | 15.83 |
| Cows bought | 0.00 | 6.04 |
| Maximum live Cows | 0.00 | 5.00 |
| Replacement proxy | 0.00 | 1.04 |
| Observed daily live-count drops | 0.00 | 0.42 |
| Cow-days | 0.00 | 67.46 |

## Economics and load

| Metric per game | V5 control | V6 Cow capacity 5 | Delta |
|---|---:|---:|---:|
| Cow spend | $0.00 | $2,416.67 | $2,416.67 |
| Wheat product spend | $0.00 | $7,959.00 | $7,959.00 |
| Milk harvested | 0.00 | 47.21 | +47.21 |
| Milk revenue | $0.00 | $12,670.60 | $12,670.60 |
| Fertilizer harvested | 0.00 | 35.42 | +35.42 |
| Fertilizer revenue | $0.00 | $3,148.22 | $3,148.22 |
| Direct cash return* | $0.00 | $5,443.15 | $5,443.15 |
| FEED actions | 0.00 | 59.83 | +59.83 |
| CARE actions | 0.00 | 55.33 | +55.33 |
| COLLECT_FERTILIZER actions | 0.00 | 35.42 | +35.42 |
| MOVE actions | 1909.25 | 1945.50 | +36.25 |
| Peak productive tiles | 27.17 | 27.17 | +0.00 |

\* Milk revenue + Fertilizer revenue - Cow purchases - purchased Wheat. This
accounting diagnostic excludes crop opportunity cost and market interaction;
causal value remains the paired benchmark margin (+$5,566.92 on these seeds).
