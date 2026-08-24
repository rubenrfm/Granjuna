# Worker V2 upper grid — TRAIN12

Only `MELON_PHASE_HIRE_FLOOR = 7, 8, 9, 10` was newly evaluated on seeds
1000–1011, both seats, against frozen Baseline V4, with 12 processes. Floor 6
was verified and reused; floor 5 was loaded only as the reference for R(6).
The 96 new games took 76.15 seconds. No TRAIN25, Validation, Holdout, or full
telemetry was opened.

| Floor | Paired mean | Trimmed | Median | LCB95 | Signs |
|---:|---:|---:|---:|---:|---:|
| 7 | +$9,440.33 | +$9,427.10 | +$9,240.25 | +$8,008.86 | 12/0/0 |
| 8 | +$8,823.38 | +$8,890.20 | +$9,448.50 | +$7,918.53 | 12/0/0 |
| 9 | +$8,481.46 | +$8,489.35 | +$8,057.00 | +$6,611.52 | 12/0/0 |
| 10 | +$7,621.00 | +$7,922.45 | +$7,773.00 | +$5,952.92 | 12/0/0 |
| 6 (reused) | +$4,740.21 | +$4,688.85 | +$3,996.00 | +$3,385.59 | 12/0/0 |

Floor 7 is the interior maximum by mean, trimmed mean, and LCB95. The direct
7-versus-8 difference is not resolved by TRAIN12: floor 7 leads by +$616.96 on
average, but the CI is [-$967.18, +$2,201.10] when expressed as 7 minus 8,
with 7/5 seed wins. Floors 9 and 10 continue downward. Floors 7 and 8 are the
two candidates eligible for a later TRAIN25 comparison.

Adjacent reward effects R(f):

| Transition | Mean | Median | 95% CI | Current/previous/ties |
|---:|---:|---:|---:|---:|
| 5→6 | +$4,105.38 | +$4,067.25 | +$3,221.47…+$4,989.28 | 12/0/0 |
| 6→7 | +$4,700.12 | +$5,444.75 | +$2,483.09…+$6,917.16 | 10/2/0 |
| 7→8 | -$616.96 | -$926.00 | -$2,201.10…+$967.18 | 5/7/0 |
| 8→9 | -$341.92 | +$29.25 | -$2,095.41…+$1,411.58 | 6/6/0 |
| 9→10 | -$860.46 | -$1,203.50 | -$2,425.89…+$704.97 | 4/8/0 |

The day-5 marginal Melon-per-hire metric M(f) is 3.375 for 5→6, 0.063 for
6→7, -0.021 for 7→8, 0.250 for 8→9, and -0.050 for 9→10. The 6→7 payoff is
therefore generated mainly by timing and maintained productive capacity after
day 5, not by a larger end-of-day-5 Melon count.

Artifacts:

- `ranking.csv`: paired ranking plus selected diagnostics.
- `marginal_comparisons.csv`: R(f), CI95, signs, and M(f).
- `marginal_by_seed.csv`: adjacent R(f) for every TRAIN seed.
- `daily_summary.csv`: daily means through day 10.
- `daily_diagnostics.csv`: exact per-game daily replay.
- `floor_7.csv` … `floor_10.csv`: the only newly executed raw benchmarks.
