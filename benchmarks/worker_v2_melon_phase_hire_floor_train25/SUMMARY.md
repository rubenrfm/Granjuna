# Worker V2 — TRAIN25 confirmation

Only floors 7 and 8 were compared on full TRAIN, seeds 1000–1024, against
frozen Baseline V4 in both seats. Seeds 1000–1011 were verified and reused;
only 1012–1024 were executed. The 52 new games took 52.56 seconds with 12
processes. Telemetry and diagnostic replay were off.

| Floor | Paired mean | Trimmed | Median | LCB95 | Signs | Win rate |
|---:|---:|---:|---:|---:|---:|---:|
| 8 | +$9,149.26 | +$9,171.46 | +$9,404.00 | +$8,591.36 | 25/0/0 | 100.00% |
| 7 | +$8,470.08 | +$8,430.61 | +$8,616.50 | +$7,524.76 | 25/0/0 | 98.00% |

Direct comparison `D = PM(7) - PM(8)`:

- Mean: -$679.18
- Median: -$268.50
- CI95: [-$1,751.27, +$392.91]
- Floor 7 wins / ties / floor 8 wins: 10 / 0 / 15

Both candidates are decisively strong against Baseline V4, while their direct
CI remains inconclusive. Under the rule written before seeds 1012–1024 were
opened, floor 7 is selected as the minimum-intervention plateau tie-break.
Floor 8 has better combined TRAIN25 point estimates, but replacing the fixed
rule after observing them would be post-hoc selection.

No Validation or Holdout seed was opened. Floor 7 alone is eligible for a
future Validation on 9000–9049.

Artifacts:

- `floor_7_seeds_1012_1024.csv` and `floor_8_seeds_1012_1024.csv`: only newly
  executed games.
- `floor_7_train25.csv` and `floor_8_train25.csv`: normalized strict
  concatenations.
- `ranking.csv`: full-TRAIN paired metrics.
- `direct_comparison_by_seed.csv` and `direct_comparison_summary.csv`: D.
- `selection.json`: application of the pre-registered rule.
