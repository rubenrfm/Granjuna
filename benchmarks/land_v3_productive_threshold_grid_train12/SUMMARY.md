# Land V3 — productive-capacity TRAIN12

- Opponent: frozen Baseline V4
- Seeds: 1000–1011, both seats
- Workers: 12
- Grid: `T = 0, 8, 12, 16, 20, 22, 24, 26`
- Games: 192 total, 24 per threshold
- Benchmark time: 155.95 seconds
- Full telemetry: disabled

| T | Paired mean | Trimmed | Median | LCB95 | + / - / = | Expanded | Mean day | Tiles at buy | Peak tiles |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26 | +$521.00 | +$417.50 | -$781.00 | -$1,400.06 | 4 / 8 / 0 | 0.0% | — | — | 24.21 |
| 16 | +$456.50 | +$228.55 | $0.00 | -$1,304.86 | 3 / 3 / 6 | 100.0% | 2.00 | 16.04 | 23.62 |
| 24 | +$138.79 | -$41.15 | -$958.25 | -$1,809.14 | 4 / 8 / 0 | 12.5% | 6.33 | 24.33 | 24.46 |
| 12 | +$117.42 | +$32.75 | $0.00 | -$1,070.83 | 2 / 2 / 8 | 100.0% | 1.00 | 12.00 | 23.54 |
| 0 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 | 100.0% | 0.00 | 0.00 | 23.29 |
| 8 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 | 100.0% | 1.00 | 8.00 | 23.29 |
| 22 | -$98.29 | -$234.65 | -$958.25 | -$2,021.30 | 4 / 8 / 0 | 16.7% | 3.75 | 22.00 | 24.29 |
| 20 | -$1,769.29 | -$1,960.80 | -$2,200.00 | -$3,456.61 | 3 / 9 / 0 | 100.0% | 3.88 | 20.04 | 22.67 |

Conclusion: no robust plateau appeared and no value advances directly to
TRAIN25. `T=16` is the only localized weak signal; values 22–26 largely behave
like the previously unstable never-expand policy. Validation 9000–9049 and
Holdout 10000–10099 were not opened.
