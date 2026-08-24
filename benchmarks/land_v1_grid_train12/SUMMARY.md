# Land V1 — TRAIN12 summary

Protocol: seeds 1000–1011, both seats, candidate modular agent versus frozen
Baseline V2, 12 workers, `TIME_EXPONENT = 2.10`, telemetry enabled.

The exact day-0 control tied Baseline V2 on every paired seed. Delaying to day 2
or 4 was strongly harmful. Day 6 mostly prevented expansion and was weakly
positive. Every configured value from day 8 through day 30 prevented both land
purchases in all 24 games and produced identical results:

- paired mean: +$672.21
- paired trimmed mean: +$564.25
- paired median: -$36.25
- paired LCB95: -$635.17
- positive / negative / neutral seeds: 6 / 6 / 0
- win rate: 54.17%

This endpoint cut mean MOVE actions by 327.58 per game (-19.1%), saved $3,000
in land, and retained essentially the same peak productive tiles (18.17 versus
18.75). It did not raise total productive spending or product revenue, so the
mechanism is primarily avoided cost plus compact logistics.

Conclusion: promising mean effect, insufficient robustness to select or promote.
Baseline V2 remains unchanged. Validation and Holdout were not used.

## TRAIN25 confirmation

The practical no-expansion endpoint was subsequently extended to seeds
1000–1024 without telemetry. It produced +$365.86 paired mean, +$292.28 trimmed
mean, -$197.00 median, -$485.93 LCB95, and 12 / 13 / 0 positive / negative /
neutral seeds. The 13 new seeds averaged only +$83.08.

This misses the pre-registered requirement for Validation (positive mean,
trimmed mean, median, and a reasonable positive-seed majority). Land V1 is
parked as inconclusive; no new Validation or Holdout block was opened.
