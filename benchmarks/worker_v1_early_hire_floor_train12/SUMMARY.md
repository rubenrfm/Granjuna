# Worker V1 — early-hire floor TRAIN12

- Opponent: frozen Baseline V4
- Seeds: 1000–1011, both seats
- Grid: `EARLY_HIRE_FLOOR = 1, 2, 3, 4, 5, 6`
- Experimental window: days 0–5
- Games: 144 total
- Workers: 12 benchmark processes
- Benchmark time: 120.61 seconds
- Diagnostic window: end of days 0–8
- Money replay error: $0 in every game
- Full telemetry: disabled

| Floor | Paired mean | Trimmed | Median | LCB95 | + / - / = |
|---:|---:|---:|---:|---:|---:|
| 1 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 |
| 2 | -$6,201.62 | -$6,165.60 | -$6,280.00 | -$7,887.37 | 0 / 12 / 0 |
| 3 | -$4,650.75 | -$4,870.20 | -$5,595.00 | -$6,321.17 | 1 / 11 / 0 |
| 4 | -$8,760.12 | -$8,986.25 | -$9,568.00 | -$10,555.10 | 0 / 12 / 0 |
| 5 | -$5,764.17 | -$5,722.40 | -$5,837.25 | -$7,643.10 | 0 / 12 / 0 |
| 6 | -$10,695.79 | -$10,836.55 | -$10,899.25 | -$11,385.09 | 0 / 12 / 0 |

The policy accelerates occupation but destroys value. `floor=4` reaches 36.88
productive tiles by day 3 versus 18.58 for V4, then falls to 6.96 by day 5
versus 12.62 for V4. The maximum hire-spend difference is only $58.33 through
day 8. The important downstream effect is crop composition: `floor=6` plants
54.08 Wheat and 12.04 Melon through day 8 versus 23.04 Wheat and 22.96 Melon for
the control. No candidate advances to TRAIN25; Baseline V4 remains champion.
