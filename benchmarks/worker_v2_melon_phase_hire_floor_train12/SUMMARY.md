# Worker V2 — Melon-phase hire floor TRAIN12

- Opponent: frozen Baseline V4
- Seeds: 1000–1011, both seats
- Window: days 4–8 only
- Grid: `MELON_PHASE_HIRE_FLOOR = 1, 2, 3, 4, 5, 6`
- Games: 144 total
- Benchmark processes: 12
- Benchmark time: 124.65 seconds
- Diagnostic window: end of days 0–10
- Money replay error: $0 in every game
- Full telemetry: disabled

| Floor | Paired mean | Trimmed | Median | LCB95 | + / - / = |
|---:|---:|---:|---:|---:|---:|
| 1 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 |
| 2 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 |
| 3 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 |
| 4 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 |
| 5 | +$634.83 | +$480.45 | -$23.00 | -$451.14 | 6 / 6 / 0 |
| 6 | +$4,740.21 | +$4,688.85 | +$3,996.00 | +$3,385.59 | 12 / 0 / 0 |

`floor=6` advances Melon planting sharply: 17.33 versus 7.71 Melons by day 5
and 28.75 versus 22.96 by day 8. By day 10 the totals nearly converge, showing
that timing rather than final volume creates the gain. Its worst paired seed is
+$1,802.50. It is the sole candidate for a future TRAIN25 confirmation; no
TRAIN25 or virgin evaluation block was opened here.
