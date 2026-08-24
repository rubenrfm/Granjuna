# Benchmark results

## Baseline V0

- Frozen: 2026-08-21
- Agent: `baselines/baseline_v0.py`
- SHA-256: `1C14CF63914C24465F517D893E43EC9034FC266F5248DE2821BD7042091139BE`
- Seeds: 100
- Games: 200
- Workers: 12
- Duration: 98.56 s
- Opponent: `starter`
- Win rate: 100%
- Mean money: $24,401.40
- Mean opponent money: $3,552.05
- Mean margin: +$20,849.35
- Median margin: +$20,752.00
- P10 margin: +$16,933.10
- Worst margin: +$11,408.00
- CSV: `baseline_v0_vs_starter_100.csv`

The baseline file is self-contained. Do not regenerate or edit it after changing
the development modules.

### Production reference vs pass

- Seeds: 100
- Games: 200
- Workers: 12
- Duration: 96.84 s
- Win rate: 100%
- Mean money: $24,297.07
- Mean opponent money: $3,000.00
- Mean margin: +$21,297.07
- Median margin: +$20,685.00
- P10 margin: +$17,731.90
- Worst margin: +$14,128.00
- CSV: `baseline_v0_vs_pass_100.csv`

## Development workflow

Quick candidate check:

```powershell
python benchmark.py --seeds 25 --opponent baseline_v0
```

Full candidate validation:

```powershell
python benchmark.py --seeds 100 --opponent baseline_v0
```

## Economy V1

Status: confirmed candidate. Baseline V0 remains frozen.

Hypothesis: use actual observed market prices instead of applying an artificial
base-price floor when estimating production ROI.

Only these four estimates changed:

- One-time crop revenue
- Ongoing crop revenue
- Animal daily revenue
- Animal total profit

The wheat feed-price floor remains unchanged.

### Filter: 25 seeds

- Games: 50
- Win rate: 62.00%
- Mean margin: +$536.52
- Paired margin mean: +$536.52
- Paired margin median: +$443.00
- Positive paired seeds: 17/25
- Negative paired seeds: 1/25
- Neutral paired seeds: 7/25
- CSV: `economy_v1_vs_baseline_v0_25.csv`

### Validation: 100 seeds

- Games: 200
- Win rate: 62.00%
- Win rate as P0: 60.00%
- Win rate as P1: 64.00%
- Mean margin: +$548.58
- Paired margin mean: +$548.58
- Paired margin median: +$435.50
- Positive paired seeds: 62/100
- Negative paired seeds: 2/100
- Neutral paired seeds: 36/100
- Approximate 95% CI for paired mean: +$416.56 to +$680.60
- Two-sided sign-test p-value, excluding ties: `2.26e-16`
- CSV: `economy_v1_vs_baseline_v0_100.csv`

## Baseline V1

- Frozen: 2026-08-21
- Source: confirmed Economy V1 candidate
- Agent: `baselines/baseline_v1.py`
- SHA-256: `C8E4EB59DF848C57C9CA431AE13664BF27EB1992CA7241E631351CB98A91664B`
- Control vs identical candidate: 50% win rate and $0 mean margin

Baseline V0 remains unchanged and available for historical comparisons.

## Market V1 — rejected

Hypothesis: do not voluntarily sell premium products below their base price;
retain forced sales at one day remaining or 70 shed items.

The 25-seed filter rejected the experiment:

- Games: 50
- Win rate: 0.00%
- Mean margin: -$9,121.94
- Paired margin mean: -$9,121.94
- Paired margin median: -$9,042.00
- Positive paired seeds: 0/25
- Negative paired seeds: 25/25
- Neutral paired seeds: 0/25
- Final sellable shed count: 0.42 items per game
- Final shed spot value: $19.12 per game
- Games with final sellable leftovers: 14/50
- Final candidate leftovers: 21 wheat in total; no premium products
- CSV: `market_v1_vs_baseline_v1_25.csv`

Conclusion: the loss was not caused by premium inventory left unsold at game
end. Delaying sales likely destroyed liquidity or realized value too late. The
Market V1 planner change was reverted; no 100-seed run was justified.

### Final-state benchmark fields

New benchmark CSVs include final money, sellable shed count, sellable shed
contents, and linear spot value for both agents. Animals are excluded from shed
metrics. Spot value uses the final observed market price and is diagnostic, not
an exact liquidation value after price impact.

## Daily telemetry

`benchmark.py` now accepts an optional diagnostic output:

```powershell
python benchmark.py --seeds 25 --opponent baseline_v1 \
  --telemetry benchmarks/experiment.telemetry.json
```

Each game contains 30 end-of-day snapshots for both agents with money, sellable
shed count and spot value, planted crop counts, animal counts, quadrants,
daily hires, cumulative sales, and cumulative seed/product/animal/land/hire
spend. It also records cumulative successful plantings per crop and
`crop_choice_counts_by_day`. Market cash flows are replayed from episode actions
and reconciled against the authoritative observed money; validated telemetry has
zero replay error.

## Economy V2A — rejected

Hypothesis: compare crops using the real number of occupied tile-days, including
the planting day, without changing revenue, prices, yields, or Planner logic.

Full tile-days tested: Wheat 5, Carrot 4, Tomato 12, Strawberry 17, Melon 11.

### Filter: 25 seeds

- Games: 50
- Win rate: 40.00%
- Mean and paired mean margin: -$73.36
- Paired median: $0.00
- Positive / negative / neutral paired seeds: 3 / 4 / 18
- CSV: `economy_v2a_vs_baseline_v1_25.csv`
- Telemetry: `economy_v2a_vs_baseline_v1_25.telemetry.json`

The high number of neutral seeds justified expanding the initially inconclusive
result.

### Validation: 100 seeds

- Games: 200
- Win rate: 45.00%
- Mean and paired mean margin: -$96.08
- Paired median: $0.00
- Positive / negative / neutral paired seeds: 10 / 16 / 74
- Approximate 95% CI for paired mean: -$159.86 to -$32.29
- CSV: `economy_v2a_vs_baseline_v1_100.csv`
- Telemetry: `economy_v2a_vs_baseline_v1_100.telemetry.json`

Telemetry shows divergence beginning around day 18. On average the candidate
replaced some Carrot with Melon and finished with $43.67 less cumulative sales
despite spending $13.25 more on seeds. Economy V2A was reverted; Baseline V1
remains champion.

## Economy V2B — neutral, not promoted

Hypothesis: estimate the yield of a one-time crop from the available horizon,
without changing ROI duration or any other decision. The implementation was
derived from the local `kaggriculture_src.py`: one initial unit plus reachable
unfertilized watering bonuses, capped at the unfertilized maximum.

Unit tests covered the requested Wheat, Carrot, and Melon boundaries and matched
the local engine formula for all one-time crops over horizons 0 through 30.

### Filter: 25 seeds

- Games: 50
- Win rate: 46.00%
- Mean and paired mean margin: -$2.42
- Paired median: $0.00
- Positive / negative / neutral paired seeds: 3 / 7 / 15
- Runtime with telemetry and 12 workers: 43.95 s
- CSV: `economy_v2b_25.csv`
- Telemetry: `economy_v2b_25_telemetry.json`

### Validation: 100 seeds

- Games: 200
- Win rate: 47.00%
- Mean and paired mean margin: +$2.54
- Paired median: $0.00
- Positive / negative / neutral paired seeds: 16 / 21 / 63
- Approximate 95% CI for paired mean: -$4.23 to +$9.30
- Runtime with telemetry and 12 workers: 145.79 s
- CSV: `economy_v2b_100.csv`
- Telemetry: `economy_v2b_100_telemetry.json`

Telemetry isolates the decision change to day 26: per game, V2B planted 0.71
fewer Wheat and 0.71 more Carrot. Tomato, Strawberry, and Melon were unchanged.
The candidate realized $132.58 more sales but spent $120.64 more on products and
$9.40 more on seeds. Conclusion: the effect is statistically indistinguishable
from zero and does not justify replacing Baseline V1.

## Economy V2C — rejected

V2C combined V2B's horizon-aware one-time yield with V2A's real tile-day
denominator. This closes the 2x2 factorial comparison against Baseline V1.

### Filter: 25 seeds

- Games: 50
- Win rate: 40.00%
- Mean and paired mean margin: -$76.14
- Paired median: $0.00
- Positive / negative / neutral paired seeds: 5 / 8 / 12
- Runtime with telemetry and 12 workers: 43.27 s
- CSV: `economy_v2c_25.csv`
- Telemetry: `economy_v2c_25_telemetry.json`

### Validation: 100 seeds

- Games: 200
- Win rate: 45.00%
- Mean and paired mean margin: -$100.35
- Paired median: $0.00
- Positive / negative / neutral paired seeds: 19 / 27 / 54
- Approximate 95% CI for paired mean: -$163.65 to -$37.05
- Runtime with telemetry and 12 workers: 144.97 s
- CSV: `economy_v2c_100.csv`
- Telemetry: `economy_v2c_100_telemetry.json`

At 100 seeds the factorial effects are:

| Model | Yield numerator | Tile-day denominator | Paired mean |
|---|---|---|---:|
| Baseline V1 | Approximate | Approximate | $0.00 |
| V2A | Approximate | Corrected | -$96.08 |
| V2B | Corrected | Approximate | +$2.54 |
| V2C | Corrected | Corrected | -$100.35 |

The estimated A-by-B interaction is -$6.81, so correcting the numerator does not
rescue the corrected tile-day denominator. V2C shifted composition toward Melon
and away from Carrot, spent $21.30 more on seeds and $114.03 more on products,
and earned only $22.98 more cumulative sales. Both decision changes were
reverted; Baseline V1 remains champion. The next ROI work should parameterize
the time exponent and optimize it empirically instead of adding more hand-tuned
formula changes.

## Economy V3 — time-exponent grid, train filter

Hypothesis: replace the fixed crop score `profit / time` with
`profit / time ** alpha`, changing no other economy or planner logic. The
default remains `alpha = 1.0`, which reproduced Baseline V1 exactly in a
three-seed control (three neutral paired seeds and $0 paired mean).

To avoid further selection on historical seeds 0–99, the benchmark now supports
`--seed-start`. This grid used train seeds 1000–1011, both seats, 12 workers,
and no telemetry. Validation seeds 2000–2049 and holdout seeds 3000–3099 remain
untouched.

| Rank | Alpha | Paired mean | Median | LCB95 | Positive / negative / neutral | Win rate | Runtime |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1.50 | +$553.71 | +$326.75 | -$40.19 | 8 / 3 / 1 | 50.00% | 18.28 s |
| 2 | 1.35 | +$489.00 | $0.00 | -$101.99 | 5 / 2 / 5 | 50.00% | 18.35 s |
| 3 | 1.20 | +$220.46 | $0.00 | -$45.09 | 3 / 1 / 8 | 45.83% | 17.88 s |
| 4 | 1.10 | +$188.75 | $0.00 | -$82.00 | 2 / 1 / 9 | 45.83% | 18.41 s |
| 5 | 1.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 | 41.67% | 18.18 s |
| 6 | 0.80 | -$228.67 | $0.00 | -$443.33 | 0 / 4 / 8 | 29.17% | 18.90 s |
| 7 | 0.90 | -$258.33 | $0.00 | -$566.40 | 0 / 3 / 9 | 33.33% | 18.45 s |

The seven runs took 128.45 seconds in total. The response is directionally
useful: every tested alpha above 1.0 was positive and both values below 1.0
were negative. However, no candidate has a positive train LCB95 at only 12
seeds, and the best value is the upper boundary of the grid. Per protocol,
Baseline V1 remains champion; the next selection step is to retest the best
two or three candidates on all 25 train seeds before touching validation.

Raw paired-game CSVs and the sorted ranking are stored under
`benchmarks/economy_v3_grid_train12/`.

### Upper grid: train seeds 1000–1011

Because alpha 1.50 won at the original upper boundary, the grid was expanded
without changing any other logic. The new ranking includes a paired trimmed
mean, computed after removing one minimum and one maximum seed margin.

| Rank | Alpha | Paired mean | Median | Trimmed mean | LCB95 | Positive / negative / neutral | Win rate |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2.00 | +$1,879.21 | +$2,026.50 | +$1,785.65 | +$1,157.44 | 12 / 0 / 0 | 83.33% |
| 2 | 2.25 | +$1,585.71 | +$1,309.75 | +$1,555.40 | +$914.07 | 11 / 1 / 0 | 75.00% |
| 3 | 1.80 | +$1,133.33 | +$873.25 | +$1,088.75 | +$475.21 | 11 / 1 / 0 | 66.67% |
| 4 | 1.65 | +$741.96 | +$596.75 | +$663.75 | +$79.20 | 9 / 3 / 0 | 62.50% |
| 5 | 1.50 | +$553.71 | +$326.75 | +$474.45 | -$40.19 | 8 / 3 / 1 | 50.00% |
| 6 | 2.50 | -$12,155.42 | -$11,614.25 | -$11,880.15 | -$14,409.26 | 0 / 12 / 0 | 0.00% |
| 7 | 3.00 | -$17,654.04 | -$17,832.75 | -$17,679.45 | -$19,035.54 | 0 / 12 / 0 | 0.00% |

The control at alpha 1.50 reproduced its previous paired mean exactly. The grid
took 133.43 seconds. It found an interior maximum at alpha 2.00 and a sharp
policy discontinuity between 2.25 and 2.50. Raw results are stored under
`benchmarks/economy_v3_grid_upper_train12/`.

### Top three: full TRAIN seeds 1000–1024

The top three interior-grid candidates were then evaluated on all 25 TRAIN
seeds, still using both seats, 12 workers, and no telemetry.

| Rank | Alpha | Paired mean | Median | Trimmed mean | LCB95 | Positive / negative / neutral | Win rate | Runtime |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2.00 | +$1,797.46 | +$1,656.50 | +$1,671.46 | +$1,201.53 | 24 / 1 / 0 | 78.00% | 39.96 s |
| 2 | 2.25 | +$1,637.68 | +$1,618.50 | +$1,629.02 | +$1,252.85 | 24 / 1 / 0 | 76.00% | 39.77 s |
| 3 | 1.80 | +$1,018.56 | +$778.50 | +$982.17 | +$592.78 | 22 / 3 / 0 | 68.00% | 41.30 s |

These three runs took 121.03 seconds. Alpha 2.00 leads on paired mean, median,
and trimmed mean; alpha 2.25 has the slightly stronger LCB95. Both are plausible
final candidates. No Validation (2000–2049) or Holdout (3000–3099) seed has been
used, and Baseline V1 remains frozen. Results are stored under
`benchmarks/economy_v3_top3_train25/`.

### Economy V3B: fine grid on full TRAIN

The final TRAIN-only search used seeds 1000–1024, both seats, 12 workers, and
no telemetry. Alpha 2.00 and 2.25 were reused after verifying that their CSVs
contained exactly the same 25 seeds and 50 games. The other nine values took
349.79 seconds in total.

| Rank | Alpha | Paired mean | Trimmed mean | Median | LCB95 | Positive / negative / neutral | Win rate |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2.05 | +$2,005.26 | +$1,909.28 | +$1,826.50 | +$1,446.71 | 24 / 1 / 0 | 82.00% |
| 2 | 2.10 | +$1,988.40 | +$1,894.48 | +$1,809.50 | +$1,430.30 | 24 / 1 / 0 | 82.00% |
| 3 | 2.15 | +$1,941.82 | +$1,853.43 | +$1,809.50 | +$1,408.19 | 24 / 1 / 0 | 80.00% |
| 4 | 2.00 | +$1,797.46 | +$1,671.46 | +$1,656.50 | +$1,201.53 | 24 / 1 / 0 | 78.00% |
| 5 | 2.20 | +$1,714.24 | +$1,620.17 | +$1,474.50 | +$1,252.34 | 24 / 1 / 0 | 80.00% |
| 6 | 2.25 | +$1,637.68 | +$1,629.02 | +$1,618.50 | +$1,252.85 | 24 / 1 / 0 | 76.00% |
| 7 | 1.95 | +$1,618.66 | +$1,504.43 | +$1,656.50 | +$966.79 | 22 / 3 / 0 | 68.00% |
| 8 | 1.90 | +$1,500.50 | +$1,421.61 | +$1,254.50 | +$888.56 | 22 / 3 / 0 | 72.00% |
| 9 | 2.30 | +$1,185.56 | +$1,417.63 | +$1,137.00 | +$451.59 | 23 / 2 / 0 | 76.00% |
| 10 | 2.35 | -$1,674.44 | -$1,172.02 | +$870.00 | -$4,275.30 | 17 / 8 / 0 | 54.00% |
| 11 | 2.40 | -$10,481.78 | -$10,532.35 | -$10,817.50 | -$12,347.15 | 0 / 25 / 0 | 6.00% |

The robust optimum is a plateau from alpha 2.05 through 2.15, rather than a
narrow isolated peak. Alpha 2.05 ranks first on paired mean, trimmed mean,
median, LCB95, positive seeds, and win rate; alpha 2.10 is the center of the
plateau and is nearly indistinguishable on all five measures. In the direct
paired comparison, alpha 2.05 and 2.10 produce identical paired margins on 21
of 25 seeds; each wins two of the remaining four, and their mean difference is
only $16.86. The complete ranking is in
`benchmarks/economy_v3b_fine_train25/ranking.csv`.

### Crop-score precipice diagnostic

A separate diagnostic compared alpha 2.25 and 2.50 on TRAIN seeds 1000–1002,
both seats. All six trajectories first diverged at the initial crop decision on
day 3, hour 0, from identical prices and state:

| Crop | Price | Score at 2.25 | Score at 2.50 |
|---|---:|---:|---:|
| Wheat | $27 | 4.3310 | 3.0625 |
| Carrot | $35 | 7.1762 | 5.4528 |
| Tomato | $60 | 0.7089 | 0.3809 |
| Strawberry | $135 | 0.6593 | 0.3201 |
| Melon | $262 | 8.3901 | 4.7181 |

Alpha 2.25 chooses Melon while alpha 2.50 chooses Carrot. At this state the
modeled profits are $1,492 for Melon over 10 days and $85 for Carrot over 3
days, which puts their exact score crossover at alpha 2.379805851. This explains
why alpha 2.35 remains on the Melon side while alpha 2.40 collapses onto the
Carrot policy. Full records are under
`benchmarks/economy_v3_precipice_diagnostic/`.

Validation and Holdout remain untouched, and Baseline V1 remains frozen.

### Economy V3 Validation protocol — pre-registered

This rule was recorded before running or inspecting any Validation result.
Only alpha 2.05 and 2.10 will be evaluated on Validation seeds 2000–2049,
using both seats against frozen Baseline V1, 12 workers, and no telemetry.
For each candidate the reported measures will be paired mean, paired median,
paired trimmed mean, LCB95, positive / negative / neutral seeds, and win rate.

The candidates will also be compared directly on each seed as
`D = PM(2.05) - PM(2.10)`, reporting mean D, median D, its normal-approximation
95% confidence interval, and direct wins / ties / losses. The selection rule is:

1. If one candidate has LCB95 above zero against Baseline V1 and the direct
   comparison is clearly favorable to it, select that candidate.
2. If both have LCB95 above zero but their direct comparison is inconclusive,
   select alpha 2.10 because it is the pre-registered center of the TRAIN
   plateau rather than the point maximum selected on TRAIN.

Only the selected candidate may proceed to Holdout. This Validation run will
not execute or inspect Holdout seeds 3000–3099.

### Economy V3 Validation results

Validation was executed exactly as pre-registered on seeds 2000–2049, both
seats, against Baseline V1 with 12 workers and no telemetry.

| Rank | Alpha | Paired mean | Trimmed mean | Median | LCB95 | Positive / negative / neutral | Win rate | Runtime |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2.10 | +$2,123.16 | +$2,117.88 | +$1,880.75 | +$1,748.70 | 48 / 2 / 0 | 79.00% | 71.75 s |
| 2 | 2.05 | +$1,797.76 | +$1,800.94 | +$1,722.00 | +$1,413.09 | 46 / 4 / 0 | 77.00% | 73.56 s |

The pre-registered direct comparison produced:

- `D = PM(2.05) - PM(2.10)` mean: -$325.40
- Median D: $0.00
- Approximate 95% CI: [-$508.33, -$142.47]
- Direct 2.05 wins / ties / 2.10 wins: 7 / 25 / 18

Both candidates clearly beat Baseline V1, and the direct confidence interval
also excludes zero in favor of alpha 2.10. Under the pre-registered first rule,
alpha 2.10 is therefore the single selected candidate for Holdout. No Holdout
seed was executed or inspected during Validation. Raw results and the direct
comparison are stored under `benchmarks/economy_v3_validation/`.

### Economy V3 Holdout protocol — pre-registered

This rule was recorded before running or inspecting any Holdout result. The
single candidate selected by Validation, alpha 2.10, will be evaluated once on
seeds 3000–3099, using both seats against frozen Baseline V1, 12 workers, and
no telemetry. Alpha will not be changed or retested regardless of the result.

Promotion to Baseline V2 requires the primary criterion:

- LCB95 of the paired margin against Baseline V1 is above zero.

All of the following robustness controls must also hold:

- paired mean above zero;
- paired median above zero;
- paired trimmed mean above zero, after removing one observation at each end;
- more positive than negative paired seeds;
- win rate above 50%.

If every condition passes, alpha 2.10 will become the agent default,
`baselines/baseline_v2.py` will be built and frozen, and its SHA-256 will be
recorded and checked against `submission.py`. If any condition fails, Baseline
V1 remains champion. No alternative alpha will be evaluated on Holdout.

### Economy V3 Holdout results and Baseline V2 promotion

The single pre-registered alpha 2.10 candidate was evaluated once on Holdout
seeds 3000–3099, both seats, against frozen Baseline V1 with 12 workers and no
telemetry. The 200 games took 127.67 seconds.

| Alpha | Paired mean | Trimmed mean | Median | LCB95 | Positive / negative / neutral | Win rate |
|---:|---:|---:|---:|---:|---:|---:|
| 2.10 | +$1,723.46 | +$1,710.45 | +$1,672.50 | +$1,440.96 | 93 / 7 / 0 | 74.00% |

The primary promotion criterion passed because LCB95 is above zero. Every
pre-registered robustness control also passed: paired mean, median, and trimmed
mean are positive; positive seeds exceed negative seeds; and win rate exceeds
50%. Economy V3 alpha 2.10 is therefore promoted to Baseline V2.

#### Baseline V2

- Origin: Economy V3
- Strategic change: `score = profit / time ** 2.10`
- TRAIN: seeds 1000–1024
- Validation: seeds 2000–2049
- Holdout: seeds 3000–3099
- Opponent: Baseline V1
- SHA-256: `9D95B139FC053B09FE84BAD1D0AAA91CE6736A76A2395CD0AA47265370DBD175`

`TIME_EXPONENT = 2.10` is now the normal modular-agent and benchmark default.
The frozen `baselines/baseline_v2.py` and regenerated `submission.py` have the
same SHA-256 shown above. Baseline V1 remains preserved as historical champion
with SHA-256
`C8E4EB59DF848C57C9CA431AE13664BF27EB1992CA7241E631351CB98A91664B`.
Raw Holdout results are stored under `benchmarks/economy_v3_holdout/`.

## Baseline V2 post-promotion radiography

The frozen, self-contained Baseline V2 was profiled without strategic changes
on TRAIN seeds 1000–1024, both seats, against Baseline V1. Telemetry was
reconstructed externally after each game. It reproduced the known alpha 2.10
TRAIN result exactly: +$1,988.40 paired mean, +$1,809.50 paired median, 24 / 1
positive / negative seeds, and 82% win rate. Maximum cash replay error was $0.

Revenue composition across 50 games was:

| Product | Mean revenue/game | Share |
|---|---:|---:|
| Melon | $15,740.30 | 62.86% |
| Wheat | $2,770.33 | 11.06% |
| Egg | $2,570.75 | 10.27% |
| Carrot | $2,524.98 | 10.08% |
| Fertilizer | $1,435.71 | 5.73% |
| Tomato / Strawberry / Milk / Wool | $0.00 | 0.00% |

The crop policy planted an average of 29.02 Wheat, 26.12 Carrot, and 23.00
Melon tiles per game. It planted zero Tomato and Strawberry. It bought 9.26
Geese per game and zero Cows or Sheep. Mean Goose purchase spend was $2,778.00;
mean Egg revenue was $2,570.75 and mean Fertilizer revenue was $1,435.71. Thus
Egg revenue alone does not repay Goose purchases, while Egg plus Fertilizer
leaves +$1,228.46 gross before Wheat purchases and the substantial action and
movement cost of the animal loop. All product purchase spend was Wheat,
averaging $2,373.10 per game, so the animal branch's true net contribution
requires a controlled experiment rather than attribution from these flows.

Land expansion is the clearest measured inefficiency. Every game bought the
first extra quadrant on day 0, immediately raising owned tiles to 50 while only
8 were productive: 16% utilization. Every game bought the next quadrant around
day 16 (mean 15.90, median 16), raising capacity to 75 while utilization fell to
about 13%. Mean end-of-day utilization never exceeded 35.16%, and no observed
game exceeded 90%. Despite this spare land, mean cash remained around $87–$173
during days 5–14, with the lowest daily cross-game P10 at $51.90.

The agent issued non-PASS actions in 99.91% of available action slots, but
70.87% of those actions were movement. It hired 74.98 workers per game for only
$97.18 total hire spend. This points to logistics/path length rather than a
shortage of raw worker actions; early land purchases may worsen both liquidity
and travel distance.

The next optimization axis with the highest measured expected value is therefore
land expansion timing, starting with a one-dimensional test that delays or
suppresses the day-0 expansion. Animal economics is the second diagnostic
candidate. Crop weights should be limited to Wheat, Carrot, and Melon if tested
later; Tomato and Strawberry are currently inactive and should not add search
dimensions.

Full per-game, per-day, and aggregate artifacts are stored under
`benchmarks/baseline_v2_radiography_train25/`. Validation and Holdout were not
executed or inspected again.

## Baseline V2 vs V0 — historical descriptive comparison

Frozen Baseline V2 was compared with Baseline V0 on historical seeds 0–99,
both seats, solely to quantify cumulative progress. The 200 games took 141.15
seconds.

| Metric | Result |
|---|---:|
| Win rate | 79.00% |
| P0 / P1 win rate | 79.00% / 79.00% |
| Paired mean | +$2,453.22 |
| Paired median | +$2,089.25 |
| Paired trimmed mean | +$2,411.21 |
| Paired LCB95 | +$2,116.18 |
| Paired P10 | +$902.30 |
| Positive / negative / neutral seeds | 98 / 2 / 0 |

These contaminated historical seeds remain excluded from all future selection.
Raw results are stored under `benchmarks/baseline_v2_vs_v0_historical100/`.

## Land V1 — pre-registered TRAIN12 grid

Baseline V2 remains frozen. Land V1 adds exactly one modular-agent experiment
parameter, `FIRST_EXPANSION_MIN_DAY`, with default zero. It gates only the
first transition from one to two quadrants; the existing second expansion rule
is unchanged. The hypothesis is that preventing the automatic day-0 purchase
can improve both productive liquidity and movement efficiency.

The initial grid is 0, 2, 4, 6, 8, 10, 12, 14, 16, and 30 on reused TRAIN
seeds 1000–1011, both seats, against frozen Baseline V2. Day 0 is the exact
control and day 30 is the practical never-expand endpoint. Each variant records
paired mean, median, trimmed mean, LCB95, seed signs, actual first and second
expansion days, final money, category spending, product revenue, MOVE actions,
peak productive tiles, and maximum observed utilization before first expansion.
Day-14 cash, spending, and revenue are also retained to separate liquidity from
logistics mechanisms. No Validation or Holdout block is opened for this grid.

## Land V1 — TRAIN12 result

The pre-registered grid completed on seeds 1000–1011, both seats, with 12
workers and telemetry enabled. The day-0 control reproduced frozen Baseline V2
exactly: all 12 paired seed margins were zero. The sum of the ten benchmark
timings was 243.046 seconds (4:03.046); this excludes only grid-driver overhead.

| Configured minimum day | Paired mean | Trimmed mean | Median | LCB95 | + / - / = | Actual first expansion | Actual second expansion |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 | 100%, day 0.00 | 100%, day 15.92 |
| 2 | -$5,431.00 | -$5,671.25 | -$5,595.25 | -$6,508.70 | 0 / 12 / 0 | 100%, day 2.00 | 100%, day 16.96 |
| 4 | -$4,288.25 | -$4,660.45 | -$4,887.25 | -$5,654.72 | 1 / 11 / 0 | 95.8%, day 4.00 | 95.8%, day 16.13 |
| 6 | +$384.54 | +$423.20 | -$36.25 | -$1,176.65 | 6 / 6 / 0 | 8.3%, day 6.50 | 8.3%, day 17.00 |
| 8 | +$672.21 | +$564.25 | -$36.25 | -$635.17 | 6 / 6 / 0 | never | never |
| 10 | +$672.21 | +$564.25 | -$36.25 | -$635.17 | 6 / 6 / 0 | never | never |
| 12 | +$672.21 | +$564.25 | -$36.25 | -$635.17 | 6 / 6 / 0 | never | never |
| 14 | +$672.21 | +$564.25 | -$36.25 | -$635.17 | 6 / 6 / 0 | never | never |
| 16 | +$672.21 | +$564.25 | -$36.25 | -$635.17 | 6 / 6 / 0 | never | never |
| 30 | +$672.21 | +$564.25 | -$36.25 | -$635.17 | 6 / 6 / 0 | never | never |

This is a discontinuous policy switch rather than a smooth timing curve. With
minimum day 8, candidate end-of-day cash never reached $1,500 during days 8–14
in any of the 24 games; the maximum was $1,249. Therefore days 8 through 30
produce the exact same no-expansion policy on this sample. Day 6 expands twice
in 24 games, while days 2 and 4 still buy both extra quadrants almost always.

The no-expansion endpoint saves all $3,000 mean land spend and reduces mean MOVE
actions from 1,716.75 to 1,389.17 per game (-327.58, or -19.1%). Peak productive
tiles barely change, from 18.75 to 18.17, and maximum utilization on the original
25 tiles averages 72.67%. This confirms that the extra land is not required for
observed peak production on these seeds.

The liquidity mechanism is mixed rather than uniformly productive. Relative to
day 0, no expansion raises candidate final money by $967.67 and day-14 cash by
$29.58, and it shifts $1,075 more into animals by day 14. Across the whole game,
however, it spends $148.75 less on seeds, $537.50 less on animals, and $1,576.83
less on products. It also earns $758.88 less Melon revenue, $2,215.70 less Egg
revenue, and $1,124.31 less Fertilizer revenue. The observed gain is therefore
better explained by avoided land cost and compact logistics than by higher total
productive investment or revenue.

Land V1 is promising but inconclusive on TRAIN12: mean and trimmed mean are
positive, while the median is slightly negative, seed signs are tied 6 / 6, and
LCB95 remains negative. Baseline V2 stays frozen and champion. No Validation or
Holdout data was opened. Raw results, telemetry, ranking, and per-game diagnostics
are stored under `benchmarks/land_v1_grid_train12/`.

## Land V1 — pre-registered TRAIN25 confirmation

Only the practical no-expansion endpoint, `FIRST_EXPANSION_MIN_DAY = 30`, will
be extended to the complete reused TRAIN block, seeds 1000–1024, both seats,
against frozen Baseline V2. The run uses 12 workers and no telemetry because the
cost, movement, utilization, and production mechanisms were already measured in
TRAIN12. No other parameter or strategy logic changes.

The decision rule is fixed before inspecting seeds 1012–1024. Land V1 is
discarded if paired mean and trimmed mean become negative or negative seeds
clearly predominate. If paired mean, trimmed mean, and median are positive with
a reasonable majority of positive seeds, Land V1 is promising enough to justify
a new independent LAND Validation block even if TRAIN25 LCB95 remains slightly
below zero. An LCB95 above zero on TRAIN25 constitutes a strong signal. No
Validation or Holdout block is opened by this confirmation run.

## Land V1 — TRAIN25 confirmation result

The no-expansion endpoint completed the 50 games in 37.40 seconds without
telemetry. The first 12 paired margins reproduced the prior grid exactly. The
13 newly added TRAIN seeds averaged only +$83.08, compared with +$672.21 for
the exploratory first 12.

| Metric | TRAIN25 result |
|---|---:|
| Paired mean | +$365.86 |
| Paired trimmed mean | +$292.28 |
| Paired median | -$197.00 |
| Paired 95% CI | [-$485.93, +$1,217.65] |
| LCB95 | -$485.93 |
| Positive / negative / neutral seeds | 12 / 13 / 0 |
| Game win rate | 48.00% |

Land V1 does not satisfy the pre-registered condition for opening an independent
Validation block: its median is negative and positive seeds are not a majority.
It also does not meet the strong-discard condition because mean and trimmed mean
remain positive and the seed signs are almost balanced. The result is therefore
classified as an inconclusive, weak expected-value signal and parked without
promotion. Baseline V2 remains frozen and champion. LAND Validation 5000–5049
and LAND Holdout 6000–6099 remain unopened. Raw paired game results are stored
in `benchmarks/land_v1_train25_min_day30.csv`.

## Animals V1 — pre-registered Goose ablation

Baseline V2 remains frozen. Animals V1 introduces exactly one modular-agent
experiment flag, `ENABLE_GOOSE_BRANCH`, defaulting to true. Setting it to false
jointly disables Goose purchases, Goose-specific Coop construction, and pickup /
place tasks for new Geese. It does not change crop logic, `TIME_EXPONENT = 2.10`,
land, hiring, selling, generic animal maintenance, fertilizer use, Cow, or Sheep.
With no initial animals and no Goose entry path, feed, care, animal harvest, and
fertilizer collection tasks disappear naturally rather than being separately
disabled.

The single ablation candidate is evaluated directly on reused TRAIN seeds
1000–1024, both seats, against frozen Baseline V2, with 12 workers and no
telemetry. Before inspecting the result, the decision rule is: proceed to a new
independent Animals Validation only if paired mean, trimmed mean, and median are
positive and positive seeds outnumber negative seeds; `LCB95 > 0` is a strong
signal. Mean and trimmed mean below zero with predominantly negative seeds is a
clear rejection. Any intermediate outcome is inconclusive. No Validation or
Holdout block is opened by this run.

## Animals V1 — Goose ablation TRAIN25 result

The 50-game no-Goose ablation completed in 39.54 seconds without telemetry.

| Metric | TRAIN25 result |
|---|---:|
| Paired mean | +$1,915.90 |
| Paired trimmed mean | +$1,989.37 |
| Paired median | +$2,032.50 |
| Paired 95% CI | [+$1,052.98, +$2,778.82] |
| LCB95 | +$1,052.98 |
| Positive / negative / neutral seeds | 22 / 3 / 0 |
| Game win rate | 72.00% |

Animals V1 satisfies every pre-registered condition, including the strong-signal
criterion. In the requested causal convention,
`V_Goose = Reward(V2) - Reward(V2 without Goose)`, the TRAIN25 estimate is
-$1,915.90: the current complete Goose branch is strongly harmful relative to
ablating it. This is an intervention result, not a claim that every possible
Goose policy is harmful; purchase caps or reduced churn remain distinct future
hypotheses.

The no-Goose candidate qualifies for a new independent Animals Validation on
seeds 7000–7049. That block and Animals Holdout 8000–8099 remain unopened in
this run. Baseline V2 remains frozen and champion pending validation. Raw game
results are stored in `benchmarks/animals_v1_no_goose_train25.csv`.

## Animals V1 — pre-registered Validation

Exactly one fixed candidate, `ENABLE_GOOSE_BRANCH = False`, will be evaluated
against frozen Baseline V2 on previously unopened Animals Validation seeds
7000–7049, both seats, for 100 games with 12 workers and no telemetry. No Goose
cap, purchase threshold, timing parameter, or other policy variant will be
tested on this block.

The candidate advances to Animals Holdout only if the primary criterion
`LCB95(paired margin) > 0` is met and every robustness control also passes:
paired mean above zero, paired trimmed mean above zero, paired median above
zero, more positive than negative seeds, and game win rate above 50%. If any
condition fails, Baseline V2 remains champion and Animals Holdout 8000–8099 is
not opened. Validation results will not be used to modify the candidate.

## Animals V1 — Validation result

The fixed no-Goose candidate completed the 100 Validation games in 73.64
seconds without telemetry.

| Metric | Validation result |
|---|---:|
| Paired mean | +$2,667.56 |
| Paired trimmed mean | +$2,654.28 |
| Paired median | +$2,669.00 |
| Paired 95% CI | [+$2,063.68, +$3,271.44] |
| LCB95 | +$2,063.68 |
| Positive / negative / neutral seeds | 46 / 4 / 0 |
| Game win rate | 75.00% |
| P0 / P1 win rate | 76.00% / 74.00% |

Animals V1 passes the primary criterion and every pre-registered robustness
control by a wide margin. The four negative paired seeds were 7012 (-$2,126.50),
7033 (-$1,161.50), 7040 (-$1,037.50), and 7049 (-$322.00); the best paired seed
was +$8,099.00, while the trimmed mean remains almost identical to the full mean.
The result is therefore not dependent on a small number of positive outliers.

`ENABLE_GOOSE_BRANCH = False` is selected as the sole candidate eligible for
Animals Holdout 8000–8099. No policy adjustment or additional Goose variant was
made after Validation, and the Holdout block remains unopened at this stage.
Baseline V2 remains frozen and champion pending that single final evaluation.
Raw results are stored in `benchmarks/animals_v1_no_goose_validation50.csv`.

## Animals V1 — pre-registered Holdout and promotion rule

Exactly the unchanged `ENABLE_GOOSE_BRANCH = False` candidate will be evaluated
once against frozen Baseline V2 on previously unopened Animals Holdout seeds
8000–8099, both seats, for 200 games with 12 workers and no telemetry. No other
Goose policy or strategy parameter will be tested before or on this block.

Promotion to Baseline V3 requires the primary criterion
`LCB95(paired margin) > 0` and every robustness control: paired mean above zero,
paired trimmed mean above zero, paired median above zero, more positive than
negative seeds, and game win rate above 50%. If every condition passes,
Baseline V3 is frozen as Baseline V2 with the Goose entry branch disabled and
`submission.py` is regenerated to the identical artifact and SHA-256. If any
condition fails, Baseline V2 remains champion. In either case, Holdout results
will not be reused to tune Goose policy.

## Animals V1 — Holdout result and Baseline V3 promotion

The unchanged no-Goose candidate completed the 200 Holdout games in 138.11
seconds without telemetry.

| Metric | Holdout result |
|---|---:|
| Paired mean | +$2,700.01 |
| Paired trimmed mean | +$2,696.82 |
| Paired median | +$2,440.00 |
| Paired 95% CI | [+$2,257.97, +$3,142.05] |
| LCB95 | +$2,257.97 |
| Positive / negative / neutral seeds | 93 / 7 / 0 |
| Game win rate | 74.50% |
| P0 / P1 win rate | 73.00% / 76.00% |

Every pre-registered promotion criterion passes. The trimmed mean is within
$3.19 of the full mean, so the result is not driven by the best +$8,548.50
paired seed. Baseline V3 is therefore promoted as Baseline V2 with the Goose
entry branch disabled.

### Baseline V3 frozen artifact

- Origin: Animals V1 complete Goose-branch ablation
- Strategic change: `ENABLE_GOOSE_BRANCH = False`
- Economy setting: `TIME_EXPONENT = 2.10`
- Land setting: `FIRST_EXPANSION_MIN_DAY = 0`
- TRAIN: seeds 1000–1024 against frozen Baseline V2
- Animals Validation: seeds 7000–7049 against frozen Baseline V2
- Animals Holdout: seeds 8000–8099 against frozen Baseline V2
- SHA-256: `461B1E6D9D33FFDC04FABC94D2D1B3B78B8D8379938ACF22BF34C3391392B022`

`baselines/baseline_v3.py` and regenerated `submission.py` are byte-identical
and share the SHA-256 above. Baseline V2 remains preserved as the historical
champion with SHA-256
`9D95B139FC053B09FE84BAD1D0AAA91CE6736A76A2395CD0AA47265370DBD175`.
The modular agent and benchmark now default to the promoted no-Goose policy,
and the benchmark recognizes `baseline_v3` as a frozen candidate or opponent.
Raw Holdout results are stored in
`benchmarks/animals_v1_no_goose_holdout100.csv`. Future Goose-policy research
must compare against Baseline V3 on new seeds; the Animals Holdout will not be
reused for tuning.

## Land V2 — pre-registered third-quadrant ablation

Baseline V3 remains frozen. Land V2 introduces one modular-agent experiment
flag, `ENABLE_THIRD_QUADRANT`, defaulting to true. The sole candidate sets it to
false, disabling only the transition from two to three quadrants. The first
transition from one to two quadrants remains exactly as in Baseline V3. The
candidate otherwise keeps `TIME_EXPONENT = 2.10`,
`FIRST_EXPANSION_MIN_DAY = 0`, and `ENABLE_GOOSE_BRANCH = False`.

The binary ablation will be evaluated directly on reused TRAIN seeds 1000–1024,
both seats, against frozen Baseline V3, using 12 workers. No full telemetry JSON
is collected. A lightweight, read-only history pass adds only the rival's actual
third-expansion day, candidate peak productive tiles, and candidate / rival MOVE
counts to the ordinary CSV.

Before inspecting the result, advancement to Land Validation requires paired
mean, paired trimmed mean, and paired median above zero, with more positive than
negative seeds. `LCB95 > 0` constitutes a strong signal. Mean and trimmed mean
below zero with predominantly negative seeds is a clear rejection; any other
outcome is inconclusive. Land Validation 5000–5049 and Land Holdout 6000–6099
remain unopened during TRAIN.

## Land V2 — third-quadrant ablation TRAIN25 result

The valid 50-game run completed in 47.96 seconds with lightweight land
diagnostics and no full telemetry JSON.

| Metric | TRAIN25 result |
|---|---:|
| Paired mean | +$1,713.46 |
| Paired trimmed mean | +$1,710.30 |
| Paired median | +$1,747.50 |
| Paired 95% CI | [+$1,486.92, +$1,940.00] |
| LCB95 | +$1,486.92 |
| Positive / negative / neutral seeds | 25 / 0 / 0 |
| Game win rate | 80.00% |
| P0 / P1 win rate | 72.00% / 88.00% |

The worst paired seed is still +$616.50 and the best is +$2,883.00. Land V2
therefore passes every pre-registered advancement condition and the strong-signal
criterion without relying on outliers.

The lightweight diagnostics isolate the mechanism. Frozen Baseline V3 bought
its third quadrant in every game on day 15 or 16 (mean 15.44, median 15). The
candidate's mean peak productive-tile count was 23.50 and its maximum was only
27, so it never approached the 50 tiles already available after the retained
first expansion. Candidate MOVE actions averaged 1,787.82 versus 1,772.46 for
Baseline V3, a small increase of 15.36 (+0.87%). The gain is therefore consistent
with avoiding the late $2,000 land cost, not with reduced movement.

In the causal convention
`V(third quadrant) = Reward(V3) - Reward(V3 without third quadrant)`, the TRAIN25
estimate is -$1,713.46. `ENABLE_THIRD_QUADRANT = False` qualifies as the sole
candidate for Land Validation 5000–5049. That block and Land Holdout 6000–6099
remain unopened. Baseline V3 stays frozen and champion pending Validation. Raw
results and lightweight diagnostics are stored in
`benchmarks/land_v2_no_third_quadrant_train25.csv`.

## Land V2 — pre-registered Validation

Exactly one unchanged candidate, `ENABLE_THIRD_QUADRANT = False`, will be
evaluated against frozen Baseline V3 on previously unopened Land Validation
seeds 5000–5049, both seats, for 100 games with 12 workers and no telemetry or
additional diagnostics. No other land timing, utilization, reserve, or expansion
variant will be tested on this block.

Advancement to Land Holdout requires the primary criterion
`LCB95(paired margin) > 0` and every robustness control: paired mean above zero,
paired trimmed mean above zero, paired median above zero, more positive than
negative seeds, and game win rate above 50%. If any condition fails, Baseline V3
remains champion and Land Holdout 6000–6099 is not opened. Validation results
will not be used to modify the fixed candidate.

## Land V2 — Validation result

The fixed no-third-quadrant candidate completed the 100 Validation games in
73.49 seconds without telemetry or diagnostics.

| Metric | Validation result |
|---|---:|
| Paired mean | +$1,838.12 |
| Paired trimmed mean | +$1,840.22 |
| Paired median | +$1,884.25 |
| Paired 95% CI | [+$1,726.38, +$1,949.86] |
| LCB95 | +$1,726.38 |
| Positive / negative / neutral seeds | 50 / 0 / 0 |
| Game win rate | 68.00% |
| P0 / P1 win rate | 58.00% / 78.00% |

Land V2 passes the primary criterion and every pre-registered robustness control.
Even the worst paired Validation seed is +$837.50; the best is +$2,738.00, and
the trimmed mean is effectively identical to the full mean. The result is highly
stable and not dependent on outliers.

`ENABLE_THIRD_QUADRANT = False` is selected as the sole candidate eligible for
Land Holdout 6000–6099. No parameter adjustment or alternative land policy was
made after Validation, and Holdout remains unopened at this stage. Baseline V3
stays frozen and champion pending that one final evaluation. Raw results are
stored in `benchmarks/land_v2_no_third_quadrant_validation50.csv`.

## Land V2 — pre-registered Holdout and promotion rule

Exactly the unchanged `ENABLE_THIRD_QUADRANT = False` candidate will be
evaluated once against frozen Baseline V3 on previously unopened Land Holdout
seeds 6000–6099, both seats, for 200 games with 12 workers and no telemetry or
diagnostics. `TIME_EXPONENT = 2.10`, `FIRST_EXPANSION_MIN_DAY = 0`, and
`ENABLE_GOOSE_BRANCH = False` remain fixed. No land variant or other strategy
parameter will be tested before or on this block.

Promotion to Baseline V4 requires the primary criterion
`LCB95(paired margin) > 0` and every robustness control: paired mean above zero,
paired trimmed mean above zero, paired median above zero, more positive than
negative seeds, and game win rate above 50%. If every condition passes,
Baseline V4 is frozen as Baseline V3 with the third-quadrant transition disabled,
and `submission.py` is regenerated to the identical artifact and SHA-256. If
any condition fails, Baseline V3 remains champion. Holdout results will not be
reused to tune land policy.

## Land V2 — Holdout result and Baseline V4 promotion

The unchanged no-third-quadrant candidate completed the 200 Holdout games in
133.31 seconds without telemetry or diagnostics.

| Metric | Holdout result |
|---|---:|
| Paired mean | +$1,866.08 |
| Paired trimmed mean | +$1,866.85 |
| Paired median | +$1,888.75 |
| Paired 95% CI | [+$1,781.94, +$1,950.22] |
| LCB95 | +$1,781.94 |
| Positive / negative / neutral seeds | 100 / 0 / 0 |
| Game win rate | 69.50% |
| P0 / P1 win rate | 71.00% / 68.00% |

Every pre-registered promotion criterion passes. The worst paired seed is still
+$878.00 and the best is +$2,779.00. The trimmed mean differs from the full mean
by only $0.77, confirming a highly stable effect with no outlier dependence.
Baseline V4 is therefore promoted as Baseline V3 with the third-quadrant
transition disabled.

### Baseline V4 frozen artifact

- Origin: Land V2 third-quadrant ablation
- Economy setting: `TIME_EXPONENT = 2.10`
- First expansion: `FIRST_EXPANSION_MIN_DAY = 0`
- Animal setting: `ENABLE_GOOSE_BRANCH = False`
- Strategic change: `ENABLE_THIRD_QUADRANT = False`
- TRAIN: seeds 1000–1024 against frozen Baseline V3
- Land Validation: seeds 5000–5049 against frozen Baseline V3
- Land Holdout: seeds 6000–6099 against frozen Baseline V3
- SHA-256: `72CBCEF645736C2A3E3423FF3BC4FC823EB2A32052E97EF391A17DFCC227E2A8`

`baselines/baseline_v4.py` and regenerated `submission.py` are byte-identical
and share the SHA-256 above. Baseline V3 remains preserved as the historical
champion with SHA-256
`461B1E6D9D33FFDC04FABC94D2D1B3B78B8D8379938ACF22BF34C3391392B022`.
The modular agent and benchmark now default to the promoted no-third-quadrant
policy, and the benchmark recognizes `baseline_v4` as a frozen candidate or
opponent. Raw Holdout results are stored in
`benchmarks/land_v2_no_third_quadrant_holdout100.csv`. Future first-expansion
research must compare against Baseline V4 on new seeds; this Holdout will not be
reused for tuning.

## Land V3 — pre-registered productive-capacity TRAIN12 grid

Land V3 tests one new dimension only: the transition from one to two quadrants
requires at least `FIRST_EXPANSION_MIN_PRODUCTIVE_TILES` currently productive
tiles. A productive tile is a planted crop or an animal-occupied tile. The
default value 0 exactly reproduces frozen Baseline V4. `TIME_EXPONENT = 2.10`,
`FIRST_EXPANSION_MIN_DAY = 0`, `ENABLE_GOOSE_BRANCH = False`, and
`ENABLE_THIRD_QUADRANT = False` remain fixed.

The initial grid is `T = 0, 8, 12, 16, 20, 22, 24, 26`, evaluated only on TRAIN
seeds 1000–1011 against frozen Baseline V4, both seats, for 24 games per value
with 12 workers. Full telemetry is disabled. In addition to paired mean,
one-observation-per-tail trimmed mean, median, LCB95, and seed signs, the run
records lightweight first-expansion diagnostics: expansion rate and actual day,
productive tiles immediately before purchase, peak productive tiles, and cash
immediately before and after the transition.

This grid is exploratory and cannot promote a policy. If it exposes a promising
plateau, only two or three candidates will advance to TRAIN25. Threshold 26 is
treated as the practical never-expand control. Land V3 Validation 9000–9049 and
Holdout 10000–10099 remain unopened, and no result from this grid authorizes
accessing either block.

## Land V3 — productive-capacity TRAIN12 result

The eight-value grid completed 192 games in 155.95 seconds with 12 workers.
Full telemetry remained disabled; only the pre-registered lightweight CSV
fields were collected.

| T | Paired mean | Trimmed mean | Median | LCB95 | + / - / = | Expand rate | Mean day | Tiles at buy | Mean peak |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26 | +$521.00 | +$417.50 | -$781.00 | -$1,400.06 | 4 / 8 / 0 | 0.0% | — | — | 24.21 |
| 16 | +$456.50 | +$228.55 | $0.00 | -$1,304.86 | 3 / 3 / 6 | 100.0% | 2.00 | 16.04 | 23.62 |
| 24 | +$138.79 | -$41.15 | -$958.25 | -$1,809.14 | 4 / 8 / 0 | 12.5% | 6.33 | 24.33 | 24.46 |
| 12 | +$117.42 | +$32.75 | $0.00 | -$1,070.83 | 2 / 2 / 8 | 100.0% | 1.00 | 12.00 | 23.54 |
| 0 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 | 100.0% | 0.00 | 0.00 | 23.29 |
| 8 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 | 100.0% | 1.00 | 8.00 | 23.29 |
| 22 | -$98.29 | -$234.65 | -$958.25 | -$2,021.30 | 4 / 8 / 0 | 16.7% | 3.75 | 22.00 | 24.29 |
| 20 | -$1,769.29 | -$1,960.80 | -$2,200.00 | -$3,456.61 | 3 / 9 / 0 | 100.0% | 3.88 | 20.04 | 22.67 |

The control `T=0` produced exactly zero paired margin on every seed, confirming
behavioral equivalence with frozen Baseline V4. `T=8` also produced the exact
same final margins as V4 despite moving the observed quadrant transition from
day 0 to day 1. `T=12` changed only four seeds and `T=16` changed six; both have
small positive means but equally many positive and negative changed seeds.
`T=20` is clearly harmful. Thresholds 22–26 mostly or completely suppress the
expansion and reproduce the unstable never-expand pattern: positive means driven
by a minority of seeds, negative medians, and predominantly negative signs.

No robust plateau emerged, so no candidate advances directly to TRAIN25 and
Land V3 Validation 9000–9049 and Holdout 10000–10099 remain unopened. The only
localized exploratory signal is around `T=16`; a new fine TRAIN12 grid around
the 12–20 discontinuity would be required before spending the full TRAIN25.
Raw results and aggregate diagnostics are stored in
`benchmarks/land_v3_productive_threshold_grid_train12/`.

## Worker V1 — pre-registered early-hire TRAIN12 grid

Baseline V4 remains frozen. Worker V1 introduces one candidate-only parameter,
`EARLY_HIRE_FLOOR`, applied solely during days 0–5 after calculating the
existing active-tile formula. The default `EARLY_HIRE_FLOOR = 1` exactly
reproduces Baseline V4. The normal formula and its maximum of four workers are
unchanged outside this temporary floor. Crops, land, animals, sales,
`TIME_EXPONENT = 2.10`, `FIRST_EXPANSION_MIN_DAY = 0`,
`FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = 0`, `ENABLE_GOOSE_BRANCH = False`, and
`ENABLE_THIRD_QUADRANT = False` remain fixed.

The initial grid is `floor = 1, 2, 3, 4, 5, 6`, evaluated only on reused TRAIN
seeds 1000–1011 against frozen Baseline V4, both seats, for 24 games per value
with 12 workers. Full 30-day telemetry is disabled. An exact lightweight replay
stops after day 8 and records daily cumulative hires and hire spend, cash, seed
spend, productive tiles, crop plantings, MOVE/DIG/PLANT/WATER/HARVEST actions,
worker-days, and first Melon planting day. Productive tiles at the ends of days
1, 2, 3, and 5 and productive actions per worker-day are explicit ranking
diagnostics.

Candidates are ranked by paired mean, one-observation-per-tail trimmed mean,
median, LCB95, and seed signs. A promising value should have positive mean,
trimmed mean, and median with more positive than negative seeds; LCB95 above
zero is considered strong evidence. This exploratory TRAIN12 grid cannot
promote a policy or open Validation/Holdout. Land remains fixed while Workers
is evaluated, and no Animals experiment is mixed into this run.

## Worker V1 — TRAIN12 result

The six-value grid completed 144 games in 120.61 seconds with 12 workers. The
early replay reported zero money-reconstruction error in every game, and no
full telemetry file was produced.

| Floor | Paired mean | Trimmed mean | Median | LCB95 | + / - / = |
|---:|---:|---:|---:|---:|---:|
| 1 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 |
| 2 | -$6,201.62 | -$6,165.60 | -$6,280.00 | -$7,887.37 | 0 / 12 / 0 |
| 3 | -$4,650.75 | -$4,870.20 | -$5,595.00 | -$6,321.17 | 1 / 11 / 0 |
| 4 | -$8,760.12 | -$8,986.25 | -$9,568.00 | -$10,555.10 | 0 / 12 / 0 |
| 5 | -$5,764.17 | -$5,722.40 | -$5,837.25 | -$7,643.10 | 0 / 12 / 0 |
| 6 | -$10,695.79 | -$10,836.55 | -$10,899.25 | -$11,385.09 | 0 / 12 / 0 |

`floor=1` produced exactly zero paired margin in all 12 seeds, proving that the
default reproduces frozen Baseline V4. Every aggressive floor is decisively
negative; no value qualifies for TRAIN25.

The intervention did accelerate early occupation. Mean productive tiles at the
end of day 3 rose from 18.58 for the control to 36.88 for `floor=4` and 37.83
for `floor=6`. The advantage was not durable: by day 5 those values had fallen
to 6.96 and 12.00 versus 12.62 for the control. For `floor=4`, this changes the
day-3 delta from +18.29 tiles to a day-5 delta of -5.67 tiles.

Hire cost is not the cause: cumulative mean spend through day 8 ranges from
$25.67 for the control to only $84.00 for `floor=6`. Instead, the worker count
feeds the unchanged seed-demand rule. By day 8, `floor=6` had planted 54.08
Wheat and only 12.04 Melon on average, versus 23.04 Wheat and 22.96 Melon for
the control. Floors 3–6 generally postpone the first Melon planting from about
day 4 to day 5. The extra capacity therefore overproduces synchronized early
Wheat, changes crop composition, and does not preserve the apparent day-3
productive-tile lead.

Absolute productive-action efficiency also does not rescue the policy:
`floor=4` reaches 7.94 productive actions per worker-day versus 7.09 for the
control while losing -$8,760.12. Worker V1 is rejected as a global early floor,
Baseline V4 remains champion, and no Validation or Holdout block is opened.
Raw games, exact daily diagnostics, daily aggregates, and the ranking are in
`benchmarks/worker_v1_early_hire_floor_train12/`.

## Worker V2 — pre-registered Melon-phase TRAIN12 grid

Worker V1 is rejected as a days-0–5 global floor, but Baseline V4 remains
frozen. Worker V2 adds one independent candidate-only parameter,
`MELON_PHASE_HIRE_FLOOR`, applied exclusively during days 4–8. Its default is
1 and must reproduce Baseline V4 exactly. `EARLY_HIRE_FLOOR` remains fixed at
1, so the rejected Wheat-phase intervention is inactive. The seed target,
forced-Wheat bootstrap, crop scoring, land, animals, sales, and
`TIME_EXPONENT = 2.10` remain unchanged.

The grid is `floor = 1, 2, 3, 4, 5, 6` on reused TRAIN seeds 1000–1011 against
frozen Baseline V4, both seats, for 24 games per value with 12 processes. No
TRAIN25, Validation, or Holdout block may be opened from this run. Full
telemetry is disabled; the exact lightweight replay records end-of-day snapshots
through day 10.

The primary outcome metrics are paired mean, trimmed mean, median, LCB95, and
seed signs. Diagnostics include cumulative Melon, Wheat, and Carrot plantings at
days 5, 8, and 10; productive tiles, cash, seed spend, and hire spend for every
day 4–10; cumulative MOVE, DIG, PLANT, WATER, and HARVEST actions; and Melon
planted per additional hire relative to `floor=1`. A promising value should
have positive mean, trimmed mean, and median with more positive than negative
seeds. `LCB95 > 0` is considered strong evidence, but this TRAIN12 grid itself
cannot promote a policy.

## Worker V2 — TRAIN12 result

The six-value grid completed 144 games in 124.65 seconds with 12 processes.
The diagnostic replay reconstructed money with zero error in every game, and
no full telemetry file was generated.

| Floor | Paired mean | Trimmed mean | Median | LCB95 | + / - / = | Win rate |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 | 45.83% |
| 2 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 | 45.83% |
| 3 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 | 45.83% |
| 4 | $0.00 | $0.00 | $0.00 | $0.00 | 0 / 0 / 12 | 45.83% |
| 5 | +$634.83 | +$480.45 | -$23.00 | -$451.14 | 6 / 6 / 0 | 50.00% |
| 6 | +$4,740.21 | +$4,688.85 | +$3,996.00 | +$3,385.59 | 12 / 0 / 0 | 100.00% |

`floor=1` is exactly seed-by-seed equivalent to frozen Baseline V4. Floors 2–4
are also behaviorally inert because the existing active-tile formula already
requests four workers in this phase. `floor=5` adds one worker on each day 4–8
and is inconclusive. `floor=6` adds two per day and is decisively positive: its
worst paired seed is still +$1,802.50 and its best is +$8,191.50.

The mechanism matches the pre-registered hypothesis. Mean cumulative Melon
plantings for the control are 7.71, 22.96, and 28.04 at days 5, 8, and 10.
For `floor=6` they are 17.33, 28.75, and 28.75. Thus the candidate has +9.62
Melons already planted by day 5, +5.79 by day 8, but only +0.71 by day 10. The
gain comes from advancing high-value planting, not materially increasing the
eventual total.

`floor=6` adds four cumulative hires through day 5 and ten through day 8,
yielding 2.41 additional early Melons per additional hire at day 5 and 0.58 at
day 8. Mean productive tiles remain above control through day 10 (23.71 versus
19.62), while cumulative day-10 hire spend rises by only $40. Seed spend by
day 10 is identical at $2,623.33, confirming that the intervention mainly
accelerates conversion of the same seed budget. It deliberately consumes
liquidity earlier: day-4 cash falls from $1,267.00 to $372.33.

Worker V2 therefore passes the pre-registered promising and strong-signal
criteria. `MELON_PHASE_HIRE_FLOOR = 6` is the sole candidate eligible for a
future TRAIN25 confirmation. No TRAIN25, Validation, or Holdout block was opened
in this experiment; Baseline V4 remains frozen champion. Raw games, exact daily
diagnostics, daily aggregates, and ranking are stored in
`benchmarks/worker_v2_melon_phase_hire_floor_train12/`.

## Worker V2 — pre-registered upper-grid correction

The first Worker V2 grid does not yet select `floor=6` for TRAIN25. Although it
won all 12 TRAIN seeds with `LCB95 = +$3,385.59`, it is the upper boundary of
the explored range and the discontinuous improvement from floor 5 to floor 6
leaves the location of the optimum unresolved.

The continuation keeps the candidate window fixed at days 4–8 and leaves all
of frozen Baseline V4 unchanged. It evaluates only
`MELON_PHASE_HIRE_FLOOR = 7, 8, 9, 10` on the same TRAIN seeds 1000–1011,
against Baseline V4 in both seats, with 12 processes. Floor 6 is reused only
after verifying that its artifact contains exactly 24 games, seeds 1000–1011
twice (one per seat), and the previously reported paired statistics. Floor 5
is loaded solely as the preceding reference for the marginal comparison; it is
not rerun. Frozen `baselines/baseline_v4.py` and `submission.py` both have SHA-256
`72CBCEF645736C2A3E3423FF3BC4FC823EB2A32052E97EF391A17DFCC227E2A8`.

Ranking metrics remain paired mean, one-observation-per-tail trimmed mean,
median, LCB95, and positive/negative/neutral seed counts. The same exact
lightweight replay records cumulative hires, cash, seed and hire spend,
productive tiles, cumulative Melon planting, and MOVE/DIG/PLANT/WATER actions
through day 10. Selected Melon snapshots are days 5, 6, 7, 8, and 10;
productive-tile snapshots are days 5–10.

For each adjacent floor, the continuation also reports
`R(f) = PM(f) - PM(f-1)` seed by seed and its mean, median, CI95, and signs.
The day-5 marginal conversion diagnostic is
`M(f) = (Melons(f) - Melons(f-1)) / (hires(f) - hires(f-1))`, using the
corresponding 24-game means. The objective is to find an interior maximum or a
robust upper plateau before selecting any candidate for TRAIN25. This run may
not open TRAIN25, Validation, or Holdout, and cannot promote a policy.

## Worker V2 — upper-grid TRAIN12 result

Only floors 7–10 were newly executed: 96 games completed in 76.15 seconds with
12 processes. Floor 6 was verified and reused, floor 5 was read only for its
adjacent marginal comparison, and no seed outside 1000–1011 was opened. The
money replay error remained exactly zero, and no full telemetry file was
generated.

| Floor | Paired mean | Trimmed mean | Median | LCB95 | + / - / = | Win rate |
|---:|---:|---:|---:|---:|---:|---:|
| 7 | +$9,440.33 | +$9,427.10 | +$9,240.25 | +$8,008.86 | 12 / 0 / 0 | 100.00% |
| 8 | +$8,823.38 | +$8,890.20 | +$9,448.50 | +$7,918.53 | 12 / 0 / 0 | 100.00% |
| 9 | +$8,481.46 | +$8,489.35 | +$8,057.00 | +$6,611.52 | 12 / 0 / 0 | 100.00% |
| 10 | +$7,621.00 | +$7,922.45 | +$7,773.00 | +$5,952.92 | 12 / 0 / 0 | 95.83% |
| 6 (reused) | +$4,740.21 | +$4,688.85 | +$3,996.00 | +$3,385.59 | 12 / 0 / 0 | 100.00% |

The upper boundary problem is resolved: floor 7 is an interior maximum by
paired mean, trimmed mean, and LCB95. Floor 8 has the highest median, but mean,
trimmed mean, and LCB95 all decline, and floors 9–10 continue the downward
trend.

| Transition | Mean R(f) | Median R(f) | 95% CI | Current / previous / ties |
|---:|---:|---:|---:|---:|
| 5 → 6 | +$4,105.38 | +$4,067.25 | +$3,221.47 to +$4,989.28 | 12 / 0 / 0 |
| 6 → 7 | +$4,700.12 | +$5,444.75 | +$2,483.09 to +$6,917.16 | 10 / 2 / 0 |
| 7 → 8 | -$616.96 | -$926.00 | -$2,201.10 to +$967.18 | 5 / 7 / 0 |
| 8 → 9 | -$341.92 | +$29.25 | -$2,095.41 to +$1,411.58 | 6 / 6 / 0 |
| 9 → 10 | -$860.46 | -$1,203.50 | -$2,425.89 to +$704.97 | 4 / 8 / 0 |

The direct 7-versus-8 comparison is not conclusive on 12 seeds despite the
rank ordering: floor 7 wins 7 seeds and floor 8 wins 5, with a mean advantage
of +$616.96 for floor 7 and a CI that crosses zero. Therefore the robust
interpretation is a narrow plateau around floors 7–8, centered on an observed
maximum at 7. Both values, rather than floor 7 alone, are eligible for a future
TRAIN25 comparison; that comparison has not been run here.

The day-5 `M(f)` diagnostic is +3.375 Melons per marginal cumulative hire for
5→6, but only +0.063 for 6→7 and becomes -0.021 for 7→8. The very large
6→7 reward gain therefore is not explained by adding more Melons before the
end-of-day-5 snapshot. Floor 7 instead sustains more productive tiles and
slightly earlier completion over the following days: its cumulative Melons on
days 5/6/7/8/10 are 17.46/23.42/26.67/28.33/28.38, versus
17.33/22.54/25.71/28.75/28.75 for floor 6. Its productive tiles on days
5–10 are 19.88/22.42/22.88/26.38/26.33/25.38, versus
17.00/17.42/17.42/22.62/23.29/23.71 for floor 6.

Beyond floor 7 the operational overhead grows while output does not. Mean
day-10 cumulative hires rise from 41.33 at floor 7 to 46.33/50.12/51.04 for
floors 8/9/10; hire spend rises from $113.67 to $178.67/$271.42/$356.71, and
MOVE actions rise from 871.25 to 963.58/1,008.67/1,011.62. Day-10 Melons are
lower at every one of those higher floors. Seed spend does not explain the
floor-7 advantage: it is $2,593.33 at floor 7, slightly below the reused
floor-6 value of $2,623.33.

The pre-existing lightweight artifact has no uniform idle/non-executed-action
field, so one was not mixed into only the newly run variants. Raw results,
daily exact diagnostics, adjacent seed comparisons, marginal summaries, and
the ranking are stored in
`benchmarks/worker_v2_melon_phase_hire_floor_upper_train12/`. Baseline V4 and
`submission.py` remain byte-identical with the frozen SHA-256, and TRAIN25,
Validation, and Holdout remain unopened.

## Worker V2 — pre-registered TRAIN25 confirmation

The upper search is closed. Only `MELON_PHASE_HIRE_FLOOR = 7` and `8` advance
to full TRAIN, seeds 1000–1024, against frozen Baseline V4 in both seats. No
other floor may be evaluated. The existing 1000–1011 artifacts are reused only
after checking both seats for every seed, their exact paired summaries, and
their SHA-256 values:

- floor 7: `F54F6929D8EF1F8A14586F84F04D9B95EE804C8A7F5F9A00D0ACA4651BDBD1AF`
- floor 8: `9F230633294DE754F68558A10165FE3ADAD48497944CD421ACDFACEF3DE633D9`

Only the missing seeds 1012–1024 are newly executed, with 12 processes and no
telemetry or diagnostic replay. Each reused and new slice is normalized to the
ordinary benchmark result schema before a strict concatenation check confirms
exactly 50 games and one game per seat for every seed 1000–1024.

For each candidate, the pre-registered metrics are paired mean, one-observation-
per-tail trimmed mean, median, LCB95, and positive/negative/neutral seed counts.
The direct paired comparison is `D_s = PM_s(7) - PM_s(8)`, reported with mean,
median, CI95, and floor-7 wins/ties/floor-8 wins.

The selection rule is fixed before opening seeds 1012–1024:

1. If both candidates have `LCB95 > 0` and the CI95 for D excludes zero, select
   the candidate favored by D.
2. If only one candidate retains a strong and robust signal against Baseline
   V4, select that candidate.
3. If both remain strong and the direct comparison is inconclusive, select
   floor 7. It has the stronger upper-grid mean, trimmed mean, and LCB95, uses
   fewer hires, and the observed 7→8 marginal return is already negative.

This confirmation selects at most one future Validation candidate. It cannot
open Worker Validation 9000–9049 or Holdout 10000–10099 and cannot alter the
days-4–8 window, Baseline V4, or any other strategic setting.

## Worker V2 — TRAIN25 confirmation result

The existing 24-game artifacts for floors 7 and 8 passed their SHA, seed/seat,
and paired-statistic checks. Only seeds 1012–1024 were newly executed: 52 games
completed in 52.56 seconds with 12 processes, without telemetry or diagnostic
replay. Strict concatenation produced exactly 50 games and both seats for every
seed 1000–1024 for each candidate.

| Floor | Paired mean | Trimmed mean | Median | LCB95 | + / - / = | Win rate |
|---:|---:|---:|---:|---:|---:|---:|
| 8 | +$9,149.26 | +$9,171.46 | +$9,404.00 | +$8,591.36 | 25 / 0 / 0 | 100.00% |
| 7 | +$8,470.08 | +$8,430.61 | +$8,616.50 | +$7,524.76 | 25 / 0 / 0 | 98.00% |

Both candidates retain an exceptionally strong and robust signal against
Baseline V4. The direct paired comparison is:

`D = PM(7) - PM(8)`

| Mean D | Median D | CI95 | 7 wins / ties / 8 wins |
|---:|---:|---:|---:|
| -$679.18 | -$268.50 | -$1,751.27 to +$392.91 | 10 / 0 / 15 |

The new 1012–1024 slice favored floor 8 by -$1,875.62 in mean D with signs
3/0/10 from floor 7's perspective, reversing the TRAIN12 point estimate of
+$616.96 and 7/0/5. The full-TRAIN interval still includes zero, so TRAIN25
does not distinguish the two policies conclusively despite floor 8 leading all
point estimates on the combined sample.

The pre-registered third rule therefore applies: both candidates are strong and
D is inconclusive, so `MELON_PHASE_HIRE_FLOOR = 7` is selected. This preserves
the minimum-intervention tie-break fixed before the 13 new seeds were observed;
the selection is not changed post hoc to floor 8. Floor 7 is the only candidate
eligible for a future Worker V2 Validation on seeds 9000–9049. Validation and
Holdout remain unopened, and Baseline V4 remains the frozen champion.

Normalized TRAIN25 games, the two raw extension slices, direct per-seed
differences, selection record, and ranking are stored in
`benchmarks/worker_v2_melon_phase_hire_floor_train25/`.

## Worker V2 — pre-registered Validation

TRAIN is closed and the pre-registered tie-break selected exactly one policy:
`MELON_PHASE_HIRE_FLOOR = 7`, applied only during days 4–8. Validation evaluates
that policy once against frozen Baseline V4 on virgin seeds 9000–9049, both
seats, for 100 games with 12 processes. Floor 8 and every other floor are
excluded. Telemetry and diagnostic replay are disabled, and no other strategic
setting may change.

Before opening Validation, the rule for eligibility to Worker V2 Holdout is:

- `LCB95 > 0`
- paired mean > 0
- one-observation-per-tail trimmed mean > 0
- paired median > 0
- positive seeds > negative seeds
- win rate > 50%

All six conditions must pass. If they do, floor 7 alone becomes eligible for a
single Holdout evaluation on seeds 10000–10099. If any condition fails,
Baseline V4 remains champion and Holdout is not opened. Validation cannot be
used to reconsider floor 8, tune the hiring window, or try any other variant.

## Worker V2 — Validation result

The single pre-selected candidate, `MELON_PHASE_HIRE_FLOOR = 7`, completed 100
games on virgin seeds 9000–9049 in 71.18 seconds with 12 processes. It was
evaluated in both seats against frozen Baseline V4, without telemetry or
diagnostic replay. No other floor was executed.

| Metric | Validation result | Pass condition | Passed |
|---|---:|---:|:---:|
| Paired mean | +$8,508.24 | > $0 | yes |
| Trimmed mean | +$8,505.38 | > $0 | yes |
| Paired median | +$8,436.25 | > $0 | yes |
| LCB95 | +$8,107.84 | > $0 | yes |
| Seed signs | 50 / 0 / 0 | positive > negative | yes |
| Win rate | 93.00% | > 50% | yes |

All six pre-registered conditions pass. Every paired seed is positive; even the
worst paired margin is +$5,323.50 and the best is +$11,830.50. Raw seat-level
win rates are also balanced at 94% as P0 and 92% as P1, so the paired result is
not hiding a problematic seat dependency.

Validation reproduces TRAIN25 almost exactly: the paired mean moves from
+$8,470.08 on TRAIN to +$8,508.24 on Validation. There is no observed
out-of-sample degradation, and the trimmed mean remains nearly identical to the
ordinary mean.

Floor 7 therefore becomes the sole policy eligible for Worker V2 Holdout on
seeds 10000–10099. Holdout has not been opened. Baseline V4 remains the frozen
champion until that one evaluation passes the promotion rule. Raw games, the
paired summary, and the machine-readable decision are stored in
`benchmarks/worker_v2_validation_floor7/`.

## Worker V2 — pre-registered Holdout and promotion rule

Exactly the unchanged `MELON_PHASE_HIRE_FLOOR = 7` candidate will be evaluated
once against frozen Baseline V4 on previously unopened Worker V2 Holdout seeds
10000–10099, both seats, for 200 games with 12 processes. Telemetry, diagnostic
replay, floor 8, alternative hiring windows, and every other strategy change
are excluded.

Promotion to Baseline V5 requires all six conditions used in Validation:

- `LCB95 > 0`
- paired mean > 0
- one-observation-per-tail trimmed mean > 0
- paired median > 0
- positive seeds > negative seeds
- game win rate > 50%

If every condition passes, Baseline V5 is frozen from the current modular
candidate with `TIME_EXPONENT = 2.10`, `FIRST_EXPANSION_MIN_DAY = 0`,
`ENABLE_GOOSE_BRANCH = False`, `ENABLE_THIRD_QUADRANT = False`, and
`MELON_PHASE_HIRE_FLOOR = 7`. `submission.py` must be regenerated to the exact
same artifact and SHA-256 while preserving Baseline V4. If any condition fails,
Baseline V4 remains champion. Holdout will not be reused to tune Worker policy.

## Worker V2 — Holdout result and Baseline V5 promotion

The unchanged `MELON_PHASE_HIRE_FLOOR = 7` candidate completed the 200 Holdout
games on virgin seeds 10000–10099 in 145.68 seconds with 12 processes. Both
seats were evaluated against frozen Baseline V4, with telemetry and diagnostic
replay disabled. Floor 8 and every other variant remained closed.

| Metric | Holdout result | Pass condition | Passed |
|---|---:|---:|:---:|
| Paired mean | +$8,442.77 | > $0 | yes |
| Trimmed mean | +$8,428.16 | > $0 | yes |
| Paired median | +$8,333.00 | > $0 | yes |
| LCB95 | +$8,065.95 | > $0 | yes |
| Seed signs | 100 / 0 / 0 | positive > negative | yes |
| Win rate | 94.00% | > 50% | yes |

Every pre-registered promotion condition passes. The P0/P1 win rates are
92%/96%; the worst paired seed is still +$2,994.50 and the best is +$15,323.50.
The trimmed mean differs from the ordinary mean by only $14.62, so the result
does not depend on extreme seeds.

The out-of-sample sequence is exceptionally stable:

| Stage | Paired mean |
|---|---:|
| TRAIN12 | +$9,440.33 |
| TRAIN25 | +$8,470.08 |
| Validation50 | +$8,508.24 |
| Holdout100 | +$8,442.77 |

Baseline V5 is therefore promoted as Baseline V4 with the days-4–8 hiring floor
set to 7.

### Baseline V5 frozen artifact

- Frozen: 2026-08-22
- Origin: Worker V2 Melon-phase hiring
- Economy setting: `TIME_EXPONENT = 2.10`
- First expansion: `FIRST_EXPANSION_MIN_DAY = 0`
- Productive-tile threshold: `FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = 0`
- Animal setting: `ENABLE_GOOSE_BRANCH = False`
- Land setting: `ENABLE_THIRD_QUADRANT = False`
- Wheat-phase hiring: `EARLY_HIRE_FLOOR = 1`
- Strategic change: `MELON_PHASE_HIRE_FLOOR = 7` during days 4–8
- TRAIN: seeds 1000–1024 against frozen Baseline V4
- Worker Validation: seeds 9000–9049 against frozen Baseline V4
- Worker Holdout: seeds 10000–10099 against frozen Baseline V4
- SHA-256: `E404738E4854ECC550C9D0BCBB3EB49F71C36B92BC8A3AE4C7B1A7976124CE55`

`baselines/baseline_v5.py` and regenerated `submission.py` are byte-identical
and share the SHA-256 above. Baseline V4 remains preserved with SHA-256
`72CBCEF645736C2A3E3423FF3BC4FC823EB2A32052E97EF391A17DFCC227E2A8`.
The modular agent and benchmark now default to the promoted floor-7 policy, and
the benchmark recognizes `baseline_v5` as a frozen candidate or opponent. Raw
Holdout games and the machine-readable decision are stored in
`benchmarks/worker_v2_holdout_floor7/`. These Holdout seeds will not be reused
for tuning the hiring window or any later strategy.

## Baseline V5 — pre-registered post-promotion radiography

This is a diagnostic replay, not a strategic experiment. Frozen Baseline V5 is
compared with frozen Baseline V4 on reused TRAIN seeds 1000–1011, both seats,
with full telemetry and 12 processes. These contaminated seeds may explain the
promoted mechanism but cannot select, reject, validate or promote any future
policy. Neither frozen artifact nor `submission.py` is modified.

The radiography will measure by day:

- cash, hires, hiring spend and active workers;
- productive and available tiles, utilization and peak occupancy;
- cumulative Wheat, Carrot, Tomato, Strawberry and Melon plantings;
- seed spend, sales value, units and revenue by product;
- MOVE, DIG, PLANT, WATER, HARVEST, PASS, available actions, used actions and
  unused action capacity;
- first-expansion timing and cash around it.

The primary windows are days 0–3, 4–8, 9–15 and 16–29, with key-day snapshots
at 0, 3, 4, 5, 6, 8, 10, 15 and 29. The current telemetry does not expose a
clean scheduler backlog; unused actions and PASS will be used only as execution
slack proxies rather than relabelled as backlog.

After the diagnostic is complete, the next experiment family will be selected
by expected value and isolated as exactly one strategic change. Before opening
new seeds it must state its hypothesis, mechanism, intervention and explicit
falsification criteria. Its first new TRAIN block begins at seed 11000.

## Baseline V5 — radiography result

The frozen diagnostic completed 24 games in 20.15 seconds. Its paired margin
reproduces the historical TRAIN12 result (+$9,440.33, 12/0/0 signs), and the
telemetry replay has zero cash error.

Days 0–3 are identical. During days 4–8 V5 runs seven workers rather than four,
plants 28.33 rather than 23.17 Melons, and issues 808.92 rather than 465 unit
actions while deliberately holding less cash. By day 15 cumulative Melon
revenue is $9,914.67 versus $2,776.29 and cash is $9,469.54 versus $2,529.17.
Final sales differ by $9,803.12 even though final seed spend differs by only
$295.00. This confirms that Worker V2 advances the high-value cash cycle.

The diagnostic also bounds the hiring opportunity: day 8 already contains 1.08
unused V5 actions/game, both policies return to four workers on day 9, and V5
plants almost no new Melons on days 9–10. Extending the fixed hiring window is
therefore not selected as the next experiment. V5 peaks at only 27.08
productive tiles with 50 available, then its active crop count falls after the
day-15 harvest. The next experiment targets the newly exposed late liquidity
and capacity rather than adding more early labor.

## Animals V2 — pre-registered late Cow capacity grid (TRAIN12)

**HIPÓTESIS.** A small late Cow allocation can turn V5's day-15 liquidity and
spare late-game action/land capacity into Milk and Fertilizer revenue, improving
paired margin against frozen Baseline V5.

**MECANISMO.** V5 receives its main Melon cash event around day 15, after which
productive tiles and required workers fall. Cows bought into pastures from that
point have enough horizon for their first Milk yield and can reuse the generic
FEED, CARE, HARVEST and fertilizer tasks already present in the planner.

**INTERVENCIÓN.** Add `MAX_COWS`, default 0. A positive value exclusively
enables pasture construction and Cow buy/pickup/place from day 15 while at least
nine days remain. The grid is 0, 1, 2, 3 and 4 on new seeds 11000–11011, both
seats, against frozen Baseline V5 with 12 processes. `MAX_COWS = 0` must be an
exact seed-by-seed reproduction of V5 or the experiment aborts. All V5 economy,
hiring, crops, land and Goose settings remain unchanged. Targeted telemetry is
enabled to quantify purchases, maximum concurrent Cows, Milk, Fertilizer,
Wheat cost and animal-task load; it is not a promotion dataset.

**FALSACIÓN.** The hypothesis is rejected at this stage if every positive target
has non-positive paired mean or trimmed mean, or if negative seeds predominate.
A variant is promising only if paired mean, trimmed mean and median are positive
with more positive than negative seeds; `LCB95 > 0` is a strong signal. If the
best result is the upper boundary 4, the grid expands upward on the same TRAIN12
before confirmation. If an interior maximum or stable plateau appears, at most
the best one or two targets advance to TRAIN25. Validation 12000–12049 and
Holdout 13000–13099 remain closed.

## Animals V2 — late Cow capacity TRAIN12 result

The exact control reproduced frozen V5 with paired margin zero on every seed.
All positive Cow targets failed the pre-registered filter:

| MAX_COWS | Paired mean | Trimmed mean | Median | LCB95 | Signs |
|---:|---:|---:|---:|---:|---:|
| 0 | $0.00 | $0.00 | $0.00 | $0.00 | 0/0/12 |
| 1 | -$1,187.96 | -$1,137.50 | -$1,131.25 | -$1,495.08 | 0/12/0 |
| 2 | -$2,389.75 | -$2,464.10 | -$2,597.50 | -$2,935.48 | 0/12/0 |
| 3 | -$2,099.42 | -$2,125.55 | -$2,420.00 | -$2,859.02 | 1/11/0 |
| 4 | -$1,857.96 | -$1,948.80 | -$2,698.75 | -$2,841.93 | 2/10/0 |

Animals V2 as implemented is rejected and does not receive TRAIN25. However,
the telemetry falsifies the intended mechanism before it cleanly measures Cow
economics: one Cow is bought on average on day 16.55 but first becomes live on
day 28.53, producing no Milk. Even at target 4 the first live day averages
23.75, with 3.08 purchases but only 1.83 maximum concurrent Cows and 1.25
replacement/churn proxy. The scheduler allowed workers without a Cow to claim
`PLACE COW`, because its inventory guard was hard-coded only for Goose.

The next step is a correctness diagnostic, not a rescue using the same TRAIN:
make `PLACE` inventory-aware for every animal, verify on an already opened seed
that Cow placement actually occurs promptly, and only then pre-register a new
logistics-aware hypothesis on a new virgin TRAIN family. Validation and Holdout
remain closed.

## Market V5 — upper-grid result and TRAIN25 preregistration

Batches 50, 75 and 100 are exactly identical on TRAIN12 at +$2,445.50 paired
mean, +$2,453.30 trimmed mean, +$2,426 median, +$2,289.75 LCB95 and 12/0
signs. Batch 40 is lower at +$2,113.50. This establishes an exact observed
policy plateau, so select batch 50 as its smallest intervention and sole
TRAIN25 candidate. Lock its TRAIN12 CSV at SHA-256
`AE757E08316BA667AA6E07DE597E7B7133DC807C4076613537DE2AC63E98A017`.
Reuse seeds 146000–146011 and execute only 146012–146024. Advance only if
paired mean, trimmed mean and median remain positive and positive seeds exceed
negatives; LCB95 > 0 is strong. Do not open Validation or Holdout yet.

## Market V6 — TRAIN25 result and Validation preregistration

The locked interval-6 candidate passes TRAIN25 149000–149024 at +$1,272.18
paired mean, +$1,307.74 trimmed mean, +$1,734.50 median, +$637.57 LCB95,
18/7 signs and 74% game win rate. Lock the combined TRAIN CSV at SHA-256
`07377186D8B6808D344091F2143C0A7C04E508FA47E1EF10F1BCB5C7D8CDB4D5`.
Run this sole unchanged candidate once on virgin Validation 150000–150049
versus frozen V23, both seats, 12 workers and no telemetry. Advance only if all
six promotion criteria pass. Holdout 151000–151099 remains closed.

## Market V6 — Validation result and Holdout preregistration

Interval 6 passes virgin Validation 150000–150049 at +$1,280.84 paired mean,
+$1,322.35 trimmed mean, +$1,653.75 median, +$763.55 LCB95, 39/11 signs and
76% game win rate. Run the unchanged sole candidate once on virgin Holdout
151000–151099 versus frozen V23, both seats, 12 workers and no telemetry.
Promote only if all six criteria pass. Do not change the cadence or Wheat
buffer after observing this Holdout.

## Market V6 — Holdout result and Baseline V24 promotion

Interval 6 passes virgin Holdout 151000–151099 at +$1,072.77 paired mean,
+$1,062.49 trimmed mean, +$1,582.00 median, +$709.63 LCB95, 63/37 signs and
63.00% game win rate. All six preregistered promotion criteria pass. Promote
`ANIMAL_FEED_PURCHASE_INTERVAL_HOURS = 6` while keeping Wheat buffer 2 and
every Baseline V23 production, market and scheduler policy unchanged. Baseline
V23 remains preserved; the V24 SHA is recorded after the reproducible build.

Frozen `baselines/baseline_v24.py` and `submission.py` are byte-identical at
SHA-256 `B9CCB7CA3617FB5F7925E00C28F904FA39EB018CD13482F5B9C0D0982C0DCEDD`.

## Market V7 — feed-purchase phase TRAIN12 preregistration

With V24's interval fixed at six hours, vary only the modular purchase phase
`ANIMAL_FEED_PURCHASE_HOUR_OFFSET = 0,1,2,3,4,5` on virgin TRAIN12
152000–152011 versus frozen V24, both seats, 12 workers and no telemetry.
Offset 0 must reproduce V24 exactly. Keep Wheat buffer 2, Cow policy, hourly
sales and every production/scheduler setting fixed. A changed phase advances
only with positive paired mean, trimmed mean and median and more positive than
negative seeds; LCB95 > 0 is strong. Validation 153000–153049 and Holdout
154000–154099 remain closed.

## Market V7 — TRAIN12 result and rejection

Offset 0 reproduces frozen V24 exactly. Every changed phase is clearly worse:
phase 2 is best among them at -$1,135.96 paired mean, -$1,363.55 trimmed mean,
-$1,978.50 median, -$2,117.05 LCB95 and 3/9 signs; phases 1, 3, 4 and 5 lose
between -$1,410.79 and -$2,012.33 mean. Close Market V7 without opening
152012–152024, Validation 153000–153049 or Holdout 154000–154099.

## Market V8 — V24-aware feed-Wheat buffer TRAIN12 preregistration

The old buffer grid was measured before the promoted six-hour cadence and is
not transportable across this interaction. Vary only
`ANIMAL_FEED_WHEAT_BUFFER = 0,1,2,3,4` on virgin TRAIN12 155000–155011 versus
frozen V24, both seats, 12 workers and no telemetry. Buffer 2 must reproduce
V24 exactly; keep purchase interval 6, phase 0, Cow policy, sales and every
production/scheduler setting fixed. A changed buffer advances only with
positive paired mean, trimmed mean and median and more positive than negative
seeds; LCB95 > 0 is strong. Boundary 0 or 4 is extended only if it wins
robustly. Validation 156000–156049 and Holdout 157000–157099 remain closed.

## Market V8 — TRAIN12 result and rejection

Buffer 2 reproduces frozen V24 exactly and every changed buffer fails clearly.
Buffer 4 is the least harmful alternative at -$1,785.00 paired mean,
-$1,910.20 trimmed mean, -$2,485.00 median, -$2,774.85 LCB95 and 2/10 signs.
Buffers 3 and 1 lose -$2,256.58 and -$3,370.29 mean; buffer 0 collapses at
-$57,739.54. Close Market V8 without opening 155012–155024, Validation
156000–156049 or Holdout 157000–157099.

## V24 animal-market radiography and Market V9 preregistration

A diagnostic-only replay on already-open Holdout seeds 151000–151001 exactly
reproduces V24. It averages 57 BUY_PRODUCT orders and $13,933.50 Wheat spend
per game, 180 FEED actions, 170.5 Milk harvested and 175.75 Fertilizer. The
late mechanism is stark: cumulative Wheat spend jumps from $7,206 on day 27
to $9,334.50 on day 28 and $13,933.50 on day 29, while cumulative feeds rise
only from 168 to 175.5 and 180. Terminal liquidation then sells 165.5 Wheat
units for only about $8,057 revenue.

**HYPOTHESIS.** Stop replenishing the unchanged buffer when too few days remain
to consume it. Add `ANIMAL_FEED_PURCHASE_MIN_DAYS_LEFT = 0` and vary only
`0,1,2,3,4,5,7` on virgin TRAIN12 158000–158011 versus frozen V24, both seats,
12 workers and no telemetry. Zero must reproduce V24 exactly. Keep cadence 6,
phase 0, buffer 2, Cow policy, sales and all other settings fixed. A changed
horizon advances only with positive paired mean, trimmed mean and median and
more positive than negative seeds; LCB95 > 0 is strong. If boundary 7 wins
robustly, extend upward on the same TRAIN12 before selection. Validation
159000–159049 and Holdout 160000–160099 remain closed.

## Market V9 — coarse TRAIN12 result and horizon-6 preregistration

The terminal horizon is beneficial and has a bounded optimum. Horizon 5 leads
at +$910.17 paired mean, +$896.90 trimmed mean, +$781.75 median, +$439.43
LCB95 and 12/0 signs; horizon 4 gives +$809.42 and 12/0. Horizon 7 degrades to
+$229.71 with negative LCB, while 0 is exact control and 1–2 are neutral.
Execute only the missing integer horizon 6 on the same TRAIN12 158000–158011,
reusing control 0 solely for the exact-control guard. Then select at most the
robust optimum/plateau for TRAIN25. Validation and Holdout remain closed.

## Market V9 — horizon-6 result and TRAIN25 preregistration

Horizon 6 gives +$1,000.92 paired mean, +$1,151.70 trimmed mean, +$1,335.00
median, +$254.59 LCB95 and 10/2 signs. The direct difference 6 minus 5 is only
+$90.75 with CI95 [-$423.08,+$604.58] and 7/5 signs. Extend only horizons 5
and 6 to TRAIN25 158000–158024, reusing the locked first 12 seeds and executing
158012–158024. If both remain strong and their direct CI is inconclusive,
select horizon 5 as the less aggressive cutoff and the candidate with stronger
TRAIN12 LCB/sign stability. Validation and Holdout remain closed.

## Market V9 — TRAIN25 result and Validation preregistration

Both candidates remain positive, but the preregistered rule selects horizon 5.
It gives +$895.44 paired mean, +$875.57 trimmed mean, +$628.00 median,
+$573.83 LCB95 and 25/0 signs. Horizon 6 gives +$707.02 and 17/8 signs. Their
direct difference PM(5)-PM(6) is +$188.42 with CI95 [-$114.26,+$491.10] and
13/12 signs, so it remains inconclusive. Lock horizon 5's TRAIN25 CSV at
SHA-256 `67060C4A2770AF207723FA8656E02671F759B5D7BA85D3759FD21DC47F0A714F`.
Run this sole unchanged candidate once on virgin Validation 159000–159049
versus frozen V24, both seats, 12 workers and no telemetry. Advance only if
LCB95, paired mean, trimmed mean and median are positive, positive seeds exceed
negatives and game win rate exceeds 50%. Holdout remains closed.

## Crops V1 — Validation result and Holdout preregistration

Weight 1.60 passes virgin Validation 162000–162049 at +$1,486.34 paired mean,
+$1,496.00 trimmed mean, +$1,659.50 median, +$1,112.35 LCB95, 42/8 signs and
82.00% game win rate. Run the unchanged sole candidate once on virgin Holdout
163000–163099 versus frozen V25, both seats, 12 workers and no telemetry.
Promote only if the same six criteria pass. Do not change the Wheat weight or
any feed/crop setting after observing Holdout.

## Crops V1 — Holdout result and Baseline V26 promotion

Weight 1.60 passes virgin Holdout 163000–163099 at +$1,525.58 paired mean,
+$1,542.01 trimmed mean, +$1,383.75 median, +$1,255.64 LCB95, 86/8/6 signs
and 85.00% game win rate. All six preregistered promotion criteria pass.
Promote `ANIMAL_FEED_WHEAT_SCORE_WEIGHT = 1.60`, applied only while animals
exist, while keeping every Baseline V25 policy unchanged. Baseline V25 remains
preserved; the V26 SHA is recorded after the reproducible build.

Frozen `baselines/baseline_v26.py` and `submission.py` are byte-identical at
SHA-256 `1B023BC4B2480FA1F85A3E43563A2FA16695D5BD9F869FF325969114244C0C9E`.

## Market V10 — V26-aware feed-purchase horizon TRAIN12 preregistration

V26's diagnostic replay on already-open Holdout seeds 163000–163001 exactly
reproduces the champion. It plants 33 Wheat and harvests 102 per game, replaces
the former late Carrot portfolio, reduces purchased Wheat spend to $3,955.50
and BUY_PRODUCT orders to 29, while averaging 184 FEED actions. Because
homegrown Wheat changes late inventory, V25's horizon-5 optimum is stale under
this promoted interaction.

Vary only `ANIMAL_FEED_PURCHASE_MIN_DAYS_LEFT = 0,3,4,5,6,7,9,12` on virgin
TRAIN12 164000–164011 versus frozen V26, both seats, 12 workers and no
telemetry. Horizon 5 must reproduce V26 exactly. Keep Wheat score 1.60,
cadence 6, phase 0, buffer 2 and every other policy fixed. A changed horizon
advances only with positive paired mean, trimmed mean and median and more
positive than negative seeds; LCB95 > 0 is strong. If boundary 12 wins
robustly, extend upward on the same TRAIN12. Validation 165000–165049 and
Holdout 166000–166099 remain closed.

## Market V9 — Validation result and Holdout preregistration

Horizon 5 passes virgin Validation 159000–159049 at +$1,066.21 paired mean,
+$1,078.68 trimmed mean, +$1,382.50 median, +$843.03 LCB95, 46/4 signs and
88.00% game win rate. Run the unchanged sole candidate once on virgin Holdout
160000–160099 versus frozen V24, both seats, 12 workers and no telemetry.
Promote only if the same six criteria pass. Do not change cadence, phase,
buffer or cutoff after observing Holdout.

## Market V9 — Holdout result and Baseline V25 promotion

Horizon 5 passes virgin Holdout 160000–160099 at +$971.03 paired mean,
+$949.17 trimmed mean, +$783.75 median, +$807.68 LCB95, 100/0 signs and
84.50% game win rate. All six preregistered promotion criteria pass. Promote
`ANIMAL_FEED_PURCHASE_MIN_DAYS_LEFT = 5` while keeping cadence 6, phase 0,
buffer 2 and every Baseline V24 policy unchanged. Baseline V24 remains
preserved; the V25 SHA is recorded after the reproducible build.

Frozen `baselines/baseline_v25.py` and `submission.py` are byte-identical at
SHA-256 `38EC8A69D004940ABB1F9EB698199E6B42B5F0AB5CC9C0655E61A2996A6F452F`.

## Crops V1 — animal-feed Wheat score TRAIN12 preregistration

V25's diagnostic replay on opened seeds 160000–160001 averages 634 PASS
actions, 25 unlocked tiles, zero Wheat planted, $6,264.50 Wheat spend and 38
Wheat units terminally sold, while preserving 180 FEED actions. This suggests
that spare execution/land may replace some purchased feed, but does not prove
Wheat dominates the Carrot crop it would displace.

Add `ANIMAL_FEED_WHEAT_SCORE_WEIGHT = 1.0`, applied only to Wheat ROI after at
least one animal exists. Vary only `1.0,1.25,1.5,2.0,3.0,4.0,6.0` on virgin
TRAIN12 161000–161011 versus frozen V25, both seats, 12 workers and no
telemetry. Weight 1 must reproduce V25 exactly; opening crop scores remain
untouched because no animals exist then. Keep feed cadence/horizon/buffer,
Cow policy, sales, land, workers and all other crop parameters fixed. A changed
weight advances only with positive paired mean, trimmed mean and median and
more positive than negative seeds; LCB95 > 0 is strong. If boundary 6 wins
robustly, extend upward on the same TRAIN12. Validation 162000–162049 and
Holdout 163000–163099 remain closed.

## Crops V1 — coarse TRAIN12 result and fine-grid preregistration

The response is discrete rather than monotone. Weight 1.25 has +$723.88 mean
but zero median, 5/4/3 signs and negative LCB; 1.50 is negative. Weight 2.00
passes the TRAIN filter at +$288.29 mean, +$415.95 trimmed mean, +$529 median
and 8/4 signs, although LCB is negative. Weights 3, 4 and 6 form an exact
inferior policy plateau at +$222.96. Resolve only the threshold neighborhood
with weights `1.60,1.70,1.80,1.90,2.10,2.25,2.50` on the same TRAIN12,
keeping all else fixed. Then advance at most the best robust candidate to
TRAIN25; Validation and Holdout remain closed.

## Crops V1 — fine-grid result and local robustness preregistration

Weight 1.60 is the only strong point found: +$604.17 paired mean, +$622.10
trimmed mean, +$750.50 median, +$35.65 LCB95 and 9/2/1 signs. Weight 1.70 is
lower with negative LCB and the policy degrades toward the 2–6 plateau; 1.50
was negative. Execute only `1.55,1.575,1.625,1.65` on the same TRAIN12 to
determine whether 1.60 belongs to a stable local plateau or a brittle point.
Then select at most one robust value for TRAIN25. Validation/Holdout stay closed.

## Crops V1 — local result and TRAIN25 preregistration

Weights 1.60 and 1.625 form a narrow robust plateau: 1.60 gives +$604.17 mean,
+$622.10 trimmed mean, +$750.50 median, +$35.65 LCB95 and 9/2/1 signs;
1.625 gives +$596.67 and +$19.42 LCB95. Weight 1.65 is lower and 1.575 loses
its LCB. Select only weight 1.60 as the simpler, smaller and slightly stronger
point. Lock its TRAIN12 CSV at SHA-256
`FC8D63DD5AC2FCB26A751815DF322564B2DBD175933FD3A779A7824368DD9106`.
Reuse 161000–161011 and execute only 161012–161024 to form TRAIN25. Advance
only if paired mean, trimmed mean and median remain positive and positive seeds
exceed negatives; LCB95 > 0 is strong. Validation/Holdout remain closed.

## Crops V1 — TRAIN25 result and Validation preregistration

Weight 1.60 strengthens on TRAIN25 161000–161024 to +$1,364.60 paired mean,
+$1,376.20 trimmed mean, +$1,153.00 median, +$869.04 LCB95, 22/2/1 signs and
84.00% game win rate. Lock its combined CSV at SHA-256
`F859D80E14E839011BE41755248F2503A9AF1572B5771683D65C820142660F83`.
Run this sole unchanged candidate once on virgin Validation 162000–162049
versus frozen V25, both seats, 12 workers and no telemetry. Advance only if
LCB95, paired mean, trimmed mean and median are positive, positive seeds exceed
negatives and game win rate exceeds 50%. Holdout remains closed.

## Market V5 — TRAIN25 result and Validation preregistration

The locked batch-50 candidate passes TRAIN25 146000–146024 at +$2,508.04
paired mean, +$2,516.20 trimmed mean, +$2,514 median, +$2,411.63 LCB95 and
25/0 signs with 100% game win rate. Lock the combined TRAIN CSV at SHA-256
`C20E5504707A21669BBED2A8B4E1CFA99CFC0790F4999EEF777907FA340499D9`.
Run this sole unchanged candidate once on virgin Validation 147000–147049
versus frozen V22, both seats, 12 workers and no telemetry. Advance only if
LCB95, paired mean, trimmed mean and median are positive, positive seeds exceed
negatives and game win rate exceeds 50%. Holdout 148000–148099 remains closed.

## Market V5 — Validation result and Holdout preregistration

Batch 50 passes virgin Validation 147000–147049 at +$2,548.64 paired mean,
+$2,544.70 trimmed mean, +$2,538.75 median, +$2,476.00 LCB95, 50/0 signs
and 99% game win rate. Run the unchanged sole candidate once on virgin Holdout
148000–148099 versus frozen V22, both seats, 12 workers and no telemetry.
Promote only if LCB95, paired mean, trimmed mean and median are positive,
positive seeds exceed negatives and game win rate exceeds 50%. No batch or
sale-policy variant may be adjusted from this Holdout.

## Animals V2B — pre-registered logistics-corrected Cow grid (TRAIN12)

The correctness diagnostic reused only opened seed 11000. With a generic
inventory-aware `PLACE` guard alone, the Cow still remained unplaced until day
29 because routine WATER work dominated the whole entry pipeline. Assigning a
single `P_COW_ENTRY = 1050` priority to BUILD_PASTURE, PICKUP COW and PLACE COW
(below critical FEED/WATER) moved first purchase to day 15 and first live Cow to
day 16. Across the two diagnostic seats it harvested 9 Milk and 11 Fertilizer on
average and produced a +$2,115 paired margin. This is mechanism verification,
not selection evidence.

**HIPÓTESIS.** Once the already-paid Cow entry pipeline is completed promptly,
one or a few late Cows can monetize V5's day-15 liquidity and improve paired
margin versus frozen V5.

**MECANISMO.** The high entry priority converts cash into a live Cow around day
16 instead of days 24–29, leaving enough time for repeated Milk, Fertilizer and
care-enhanced production. The normal feed, harvest, sales, hiring, crop and land
policies remain untouched.

**INTERVENCIÓN.** Keep the fixed, inventory-correct Cow logistics pipeline and
vary only `MAX_COWS = 0, 1, 2, 3, 4`. Default 0 remains inert and must reproduce
V5 with zero paired margin per seed. Run new TRAIN12 seeds 14000–14011, both
seats, against frozen Baseline V5 with 12 processes and targeted animal
telemetry. Seeds 11000–11011 are diagnostic-only and are not reused. Validation
15000–15049 and Holdout 16000–16099 remain closed.

**FALSACIÓN.** Reject the corrected Cow branch if every positive target has a
non-positive mean or trimmed mean, or negative seeds predominate. A target is
promising only with positive paired mean, trimmed mean and median plus more
positive than negative seeds; positive LCB95 is strong. An upper-bound maximum
requires expansion on the same TRAIN12. An interior maximum or stable plateau
may send at most the best one or two capacities to TRAIN25 14000–14024.

## Animals V2B — coarse TRAIN12 result and pre-registered upper grid

The exact control reproduced frozen V5 seed by seed. Correcting the entry
pipeline changes the conclusion completely: `MAX_COWS = 2, 3, 4` all have
positive mean, trimmed mean, median and LCB95, each with 11/1 seed signs. The
upper boundary 4 leads with +$4,044.92 paired mean, +$4,081.35 trimmed mean,
+$4,543.75 median and +$2,760.65 LCB95. It buys 4.92 Cows per game for four
maximum live Cows, so some replacement churn remains, but the economic signal
is strong.

Because 4 is the boundary and performance rises from 1 through 4, no capacity
is selected yet. On the same already-open TRAIN12 seeds 14000–14011, extend
only to `MAX_COWS = 5, 6, 8, 10`, reusing exact results 0–4. This sparse upper
grid is intended to find the saturation region without opening any new data.
If its best result remains the upper boundary 10, expand again; otherwise send
at most the best value and one adjacent/plateau value to TRAIN25. Selection is
based on paired mean, trimmed mean, median, LCB95, signs and marginal return,
preferring the smaller capacity when estimates form an unresolved plateau.
Validation 15000–15049 and Holdout 16000–16099 remain closed.

## Animals V2B — upper-grid result and gap-fill rule

The sparse upper grid finds saturation rather than continued boundary growth:
capacity 5 leads at +$5,566.92 paired mean (+$3,715.48 LCB95), capacity 8 is
nearly tied at +$5,503.71 (+$3,324.31 LCB95), while 6 drops to +$4,207.29 and
10 to +$3,478.83. All four upper variants retain positive LCB95, but the
non-smooth 5/6/8 pattern does not yet identify whether 8 belongs to a robust
7–8 plateau or is an isolated discrete-policy peak.

Before opening the remaining TRAIN seeds, fill only the missing capacities 7
and 9 on the same 14000–14011 data, reusing all completed values 0–6, 8 and 10.
After this gap fill, no further capacity is explored on TRAIN12: advance at
most two candidates representing the best robust peak/plateau to TRAIN25.
Prefer the smaller capacity when their direct paired comparison is
inconclusive, because it incurs less animal churn, feed spend and operational
load. Validation and Holdout remain closed.

## Animals V2B — pre-registered TRAIN25 confirmation

The gap fill closes the coarse search. Capacity 7 reaches +$3,981.42 mean and
capacity 9 +$2,971.88, both below the two robust peaks. Only capacities 5 and 8
advance to full TRAIN25. Their first 12-seed raw files are locked by SHA-256
(`02FBD622...FCB43F` for 5 and `38E3827F...85CED` for 8); execute only new
seeds 14012–14024, both seats, against frozen V5 without telemetry, and combine
only after verifying hashes, seed/seat coverage and the recorded TRAIN12
statistics.

For each candidate require positive paired mean, trimmed mean and median, more
positive than negative seeds, and treat positive LCB95 as strong. Compare them
directly by seed with `D = PM(5) - PM(8)`, reporting mean, median, CI95 and
5/ties/8. If both remain strong and the direct CI excludes zero, select the
favored capacity. If only one remains strong, select it. If both remain strong
and direct D is inconclusive, select 5 as the pre-registered minimum-capacity
tiebreak because it uses fewer purchases, less replacement churn, less Wheat
and fewer animal operations. No other capacity may enter TRAIN25, and
Validation 15000–15049 remains closed until this selection completes.

## Animals V2B — TRAIN25 result and pre-registered Validation

Both candidates remain strongly positive on full TRAIN25. Capacity 5 records
+$4,935.54 paired mean, +$5,086.85 trimmed mean, +$4,616.00 median,
+$3,527.78 LCB95 and 23/2 signs. Capacity 8 records +$4,822.62 mean,
+$5,129.57 trimmed mean, +$5,689.50 median, +$2,671.90 LCB95 and 20/5 signs.
Their direct difference `PM(5)-PM(8)` is +$112.92 with CI95
[-$1,168.58, +$1,394.42] and 12/0/13 direct signs. The comparison is
inconclusive, so the pre-registered minimum-capacity rule selects only
`MAX_COWS = 5`; capacity 8 is closed and cannot be revived using Validation.

Run Animals V2B Validation once on virgin seeds 15000–15049, both seats,
against frozen Baseline V5, 12 workers and no telemetry. Pass to Holdout only
if LCB95, paired mean, paired trimmed mean and paired median are positive,
positive seeds exceed negative seeds, and game win rate exceeds 50%. If any
criterion fails, V5 remains champion and 16000–16099 stay unopened. If all
pass, only capacity 5 may enter Holdout 16000–16099; no Cow parameter may be
changed using Validation.

## Animals V2B — Validation result and pre-registered Holdout

The locked capacity-5 policy passes every Validation criterion on virgin seeds
15000–15049: +$5,837.57 paired mean, +$5,854.60 trimmed mean, +$5,585.75
median, +$4,866.22 LCB95, 48/2/0 seed signs and 83.00% game win rate. It is
therefore the sole policy permitted to enter Animals V2B Holdout.

Run exactly once on seeds 16000–16099, both seats, against frozen Baseline V5,
12 workers and no telemetry. Promote to Baseline V6 only if LCB95, paired mean,
paired trimmed mean and paired median are positive, positive seeds exceed
negative seeds, and win rate exceeds 50%. If any criterion fails, Baseline V5
remains champion. No capacity, timing or Cow-logistics parameter may be changed
after observing Holdout, and capacity 8 remains closed.

## Animals V2B — Holdout result and Baseline V6 promotion

The locked `MAX_COWS = 5` policy passes every pre-registered Holdout criterion
on virgin seeds 16000–16099:

| Metric | Result |
|---|---:|
| Paired mean | +$5,136.74 |
| Paired trimmed mean | +$5,223.67 |
| Paired median | +$5,834.00 |
| LCB95 | +$4,417.21 |
| Positive / negative / neutral seeds | 91 / 9 / 0 |
| Game win rate | 80.00% |

Animals V2B is promoted as Baseline V6: Baseline V5 plus an inventory-correct,
high-priority Cow entry pipeline beginning on day 15 and a simultaneous Cow
capacity of five. All V5 economy, crop, hiring, land and Goose policies remain
unchanged. Frozen `baselines/baseline_v5.py` retains SHA-256
`E404738E...124CE55`.

### Baseline V6 frozen artifact

- `MAX_COWS = 5`
- `COW_BRANCH_MIN_DAY = 15`
- `P_COW_ENTRY = 1050`
- generic inventory guard for animal `PLACE` tasks
- SHA-256: `536B02E29EBD03EFBA7C2EB43E7050441D43611A475EDE7BD6530A907FF09132`

`baselines/baseline_v6.py` and regenerated `submission.py` are byte-identical.
The full suite passes 31 tests. A smoke comparison on already-open seeds
14000–14002 gives exactly zero paired margin for modular V6 versus frozen V6
on every seed. Benchmark defaults and frozen-candidate/opponent resolution now
recognize V6. Animals V2B selection, Validation and Holdout are closed and
must not be reused to tune Cow capacity or timing.

Before selecting a new strategic intervention, reuse the existing 14000–14011
targeted telemetry for a post-promotion V6 Cow radiography. This is diagnostic
only: quantify daily live Cows, purchases/replacement proxy, Milk and
Fertilizer revenue, Wheat spend and animal action load relative to the exact
capacity-0 V5 control. No new seed is opened and no parameter is selected by
this replay.

## Baseline V6 — Cow radiography result

The reused TRAIN12 telemetry closely reconciles mechanism and causal value.
V6 buys 6.04 Cows for a maximum of 5.00 live, starts buying on day 15.00 and
reaches its first live Cow on day 15.83. It accumulates 67.46 Cow-days and has
a 1.04-purchase replacement proxy. Per game it spends $2,416.67 on Cows and
$7,959.00 on Wheat, earns $12,670.60 from Milk and $3,148.22 from Fertilizer,
and therefore has a direct accounting return of +$5,443.15. That nearly equals
the +$5,566.92 paired benchmark margin on these seeds. Peak productive crop
tiles are unchanged (27.17), and the branch adds only 36.25 MOVE actions despite
59.83 FEED, 55.33 CARE and 35.42 fertilizer collections.

The capacity axis is closed. The next uncertainty is timing: day 15 was chosen
mechanistically around the Melon cash event but never optimized, and 67.46
Cow-days suggests that an earlier post-hiring entry could compound more Milk
and Fertilizer revenue.

## Animals V3 — pre-registered Cow entry-day grid (TRAIN12)

**HYPOTHESIS.** Starting the already-promoted five-Cow pipeline shortly after
the days-4–8 worker phase can increase productive Cow-days and revenue without
disrupting the high-value Melon bootstrap; starting too early or too late will
reduce paired margin.

**INTERVENTION.** Expose `COW_BRANCH_MIN_DAY`, default 15, affecting only Cow
pasture construction and Cow purchase eligibility. Keep `MAX_COWS = 5`, Cow
entry priority 1050, inventory-correct placement and every other V6 setting
unchanged. Run days 9, 11, 13, 15, 17 and 19 on new TRAIN12 seeds
17000–17011, both seats, against frozen Baseline V6 with 12 processes. Targeted
animal telemetry is diagnostic; day 15 must reproduce V6 with zero paired
margin seed by seed.

**DECISION.** A variant is promising only with positive paired mean, trimmed
mean and median plus more positive than negative seeds; positive LCB95 is a
strong signal. If the best value is boundary 9, expand earlier on the same
TRAIN12; if boundary 19, test the remaining feasible late boundary before
selection. Once an interior maximum or stable plateau appears, send at most the
best one or two days to TRAIN25 17000–17024. Prefer the later day when a direct
comparison is inconclusive because it commits capital for less time and perturbs
less of the crop phase. Validation 18000–18049 and Holdout 19000–19099 remain
closed.

## Market V14 — TRAIN12 result and rejection

Offset 0 remains the only robust phase. Every changed offset fails the TRAIN
filter; offset 8 is closest but still has -$39.83 paired mean, -$68.10 trimmed
mean, -$182 median, -$597.21 LCB95 and 5/7 signs. Close Market V14 without
TRAIN25, Validation or Holdout.

## Market V15 — V31 feed-purchase-horizon preregistration

**HYPOTHESIS.** V31 halves purchase frequency but inherits the seven-days-left
cutoff selected under a six-hour cadence. The last eligible purchase and the
late Cow escape/revenue tradeoff may therefore have shifted.

**INTERVENTION.** Keep every V31 setting fixed and vary only
`ANIMAL_FEED_PURCHASE_MIN_DAYS_LEFT = 0,3,4,5,6,7,8,9,10,12` on virgin
TRAIN12 206000–206011 versus frozen V31, both seats, 12 workers and no
telemetry. Horizon 7 must reproduce V31 exactly.

**FALSIFICATION/SELECTION.** A changed horizon advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. Resolve boundaries before advancing at most two candidates
to TRAIN25 206000–206024. Validation 207000–207049 and Holdout
208000–208099 remain closed.

## Market V15 — TRAIN12 result and TRAIN25 preregistration

Horizon 8 is a resolved interior maximum at +$470.75 paired mean, +$498.60
trimmed mean, +$530.50 median, +$386.61 LCB95 and 12/0 signs. Exact control 7
is zero and horizon 9 already has negative mean, while all other changes fail.
Lock horizon 8's CSV at SHA-256
`F3E1371B3407A1BE4D41AE78E89CA026A7E32A45E7B64084025B742399A2809D`.
Reuse 206000–206011 and execute only 206012–206024. Advance only if paired
mean, trimmed mean and median stay positive and positive seeds exceed negative;
LCB95 > 0 is strong. Validation and Holdout remain closed.

## Market V15 — TRAIN25 result and Validation preregistration

Horizon 8 confirms on TRAIN25 206000–206024 at +$383.08 paired mean, +$407.96
trimmed mean, +$526 median, +$256.10 LCB95 and 22/2/1 signs. Lock the combined
CSV at SHA-256
`FF2AE6527A28D4774BE06FEAE6526CFB2345893E5BB5F291BF859572A070FF5E`.
Run this sole unchanged candidate once on virgin Validation 207000–207049
versus frozen V31, both seats, 12 workers and no telemetry. Advance only if all
six promotion criteria pass. Holdout remains closed.

## Market V15 — Validation result and Holdout preregistration

Horizon 8 passes virgin Validation 207000–207049 at +$289.05 paired mean,
+$280.07 trimmed mean, +$443.50 median, +$167.82 LCB95, 37/13/0 signs and
74.00% winrate. All six preregistered criteria pass. Run this sole unchanged
candidate once on virgin Holdout 208000–208099 versus frozen V31, both seats,
12 workers and no telemetry. Promote only if LCB95 > 0, paired mean, trimmed
mean and median are positive, positive seeds exceed negative seeds, and
winrate > 50%. Do not adjust the horizon or reuse Holdout if any criterion
fails.

## Market V15 — Holdout result and rejection

Horizon 8 fails the primary promotion criterion on virgin Holdout
208000–208099: +$59.02 paired mean, +$91.63 trimmed mean, +$381 median,
-$101.94 LCB95, 67/33/0 signs and 66.00% winrate. Five robustness controls are
positive, but LCB95 is not. Per preregistration, do not promote or retune from
this Holdout. V31 remains champion and Market V15 is closed.

## Market V16 — V31-aware feed-Wheat buffer preregistration

**HYPOTHESIS.** V31 doubled the feed-purchase interval from six to twelve hours,
so the inherited two-units-per-animal Wheat buffer may no longer be calibrated
to the replenishment cadence. The V31 radiography spends about $6.5k on Wheat
and executes 18 product-purchase orders per side.

**INTERVENTION.** Keep frozen V31 fixed and vary only
`ANIMAL_FEED_WHEAT_BUFFER = 0,1,2,3,4` on virgin TRAIN12 209000–209011,
both seats, 12 workers and no telemetry. Buffer 2 must reproduce V31 exactly.
Reserve TRAIN25 209000–209024, Validation 210000–210049 and Holdout
211000–211099.

**FALSIFICATION/SELECTION.** A changed buffer advances only with positive paired
mean, trimmed mean and median and more positive than negative seeds; LCB95 > 0
is strong. Extend before TRAIN25 if a boundary wins robustly. Otherwise advance
at most one resolved interior candidate. Validation and Holdout remain closed.

## Market V16 — TRAIN12 result and rejection

Buffer 2 is a sharp exact optimum on TRAIN12 209000–209011. Buffer 1 loses
-$7,291.67 paired mean, buffer 3 -$5,357.75, buffer 4 -$7,515.17 and buffer 0
-$53,047.17; no change passes any robust filter. Close Market V16 without
opening TRAIN25, Validation or Holdout. V31 remains champion.

## Animals V24 — V31 terminal Cow-replacement preregistration

**HYPOTHESIS.** V31 reaches 16 live Cows but its radiography buys exactly 16
total and the herd falls from 16 to 6.25 between days 24 and 28. Historical
horizon grids stopped at seven days left, so they never activated terminal
replacement. Some late replacements may recover $400 purchase and operating
cost through Milk while reusing already-built empty Pastures.

**INTERVENTION.** Keep frozen V31 fixed and vary only
`COW_MIN_DAYS_LEFT_TO_BUY = 1,3,5,6,7,8,9` on virgin TRAIN12
212000–212011, both seats, 12 workers and targeted telemetry. Horizon 9 must
reproduce V31 exactly. Record Cow purchases/max live Cows, Milk revenue and
Wheat product spend. Reserve TRAIN25 212000–212024, Validation 213000–213049
and Holdout 214000–214099.

**FALSIFICATION/SELECTION.** A changed horizon advances only with positive paired
mean, trimmed mean and median and more positive than negative seeds; LCB95 > 0
is strong. Resolve a winning boundary or missing neighbor before TRAIN25.
Validation and Holdout remain closed.

## Animals V24 — TRAIN12 result and rejection

Horizons 5–9 reproduce V31 exactly with 16 total/maximum live Cows. Horizon 3
buys 16.42 Cows, leaves Milk revenue unchanged and loses -$155.12 mean with
0/1/11 signs. Horizon 1 buys 18.58 Cows, slightly lowers Milk revenue and loses
-$1,108.67 mean, -$616.20 trimmed mean and 0/2/10 signs. Terminal replacement
adds purchase/logistics cost without output. Close Animals V24 without TRAIN25,
Validation or Holdout; V31 remains champion.

## Animals V25 — V31-aware early Cow-capacity preregistration

**HYPOTHESIS.** The early capacity of eight was calibrated for a 13-Cow herd
whose full-capacity day was 15. V31 instead targets 16 Cows from day 12 and its
radiography jumps from about five live Cows on day 12 to fourteen on day 13.
The inherited early stage may be too low or create avoidable logistics shock.

**INTERVENTION.** Keep frozen V31 fixed and vary only
`EARLY_COW_CAPACITY = 4,6,7,8,9,10,12,14,16` on virgin TRAIN12
215000–215011, both seats, 12 workers and targeted animal/crop telemetry.
Capacity 8 must reproduce V31 exactly. Reserve TRAIN25 215000–215024,
Validation 216000–216049 and Holdout 217000–217099.

**FALSIFICATION/SELECTION.** A changed capacity advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. Resolve immediate neighbors around any promising maximum
before advancing at most two candidates to TRAIN25. Validation and Holdout
remain closed.

## Animals V25 — TRAIN12 result and rejection

Capacities 8,9,10,12,14 and 16 reproduce V31 exactly: liquidity and executable
Pasture logistics cap the effective early policy at eight. Lower capacities are
harmful: 7 loses -$3,720.92 paired mean, 4 loses -$5,745.00 and 6 loses
-$14,500.29 while buying 20.04 total Cows through churn. Close Animals V25
without TRAIN25, Validation or Holdout; V31 remains champion.

## Animals V26 — V31-aware Cow-branch-day preregistration

**HYPOTHESIS.** V31 enables Pasture construction on day 6 but targeted
telemetry shows the first Cow cannot be bought or placed until day 12. Delaying
the infrastructure gate may preserve Melon capacity without delaying effective
Cow entry, now that full capacity also starts on day 12.

**INTERVENTION.** Keep frozen V31 fixed and vary only
`COW_BRANCH_MIN_DAY = 6,8,9,10,11,12` on virgin TRAIN12 218000–218011,
both seats, 12 workers and targeted animal/crop telemetry. Day 6 must reproduce
V31 exactly. The historical V11 grid is stale because it used a ten-Cow herd
and full-capacity day 15. Reserve TRAIN25 218000–218024, Validation
219000–219049 and Holdout 220000–220099.

**FALSIFICATION/SELECTION.** A changed day advances only with positive paired
mean, trimmed mean and median and more positive than negative seeds; LCB95 > 0
is strong. Resolve immediate neighbors or an upper boundary before TRAIN25.
Validation and Holdout remain closed.

## Animals V26 — TRAIN12 result and rejection

Branch days 6,8,9,10 and 11 reproduce V31 exactly: no usable empty tile makes
the gate active earlier. Day 12 is one scheduling step too late and loses
-$17,600.79 paired mean with 0/12 signs, despite eventually buying 16 Cows.
The existing gate is behaviorally a day-11 just-in-time preparation. Close
Animals V26 without TRAIN25, Validation or Holdout; V31 remains champion.

## Animals V27 — V31-aware Cow-entry-priority preregistration

**HYPOTHESIS.** `P_COW_ENTRY = 1050` was calibrated with five Cows. V31 creates
a 16-Cow logistics shock from day 12; the inherited priority sits above normal
FEED/WATER but below critical tasks. A nearby tier may balance prompt
BUILD/PICKUP/PLACE against existing crop and animal maintenance more profitably.

**INTERVENTION.** Keep frozen V31 fixed and vary only
`P_COW_ENTRY = 900,950,1000,1050,1100,1150,1200` on virgin TRAIN12
221000–221011, both seats, 12 workers and targeted animal telemetry. Priority
1050 must reproduce V31 exactly. Reserve TRAIN25 221000–221024, Validation
222000–222049 and Holdout 223000–223099.

**FALSIFICATION/SELECTION.** A changed priority advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. Resolve immediate neighbors around a promising maximum
before TRAIN25. Validation and Holdout remain closed.

## Animals V27 — TRAIN12 result and rejection

Priority 1050 is a sharp exact optimum on TRAIN12 221000–221011. Its nearest
lower neighbor 1000 loses -$3,820.92 paired mean and nearest upper neighbor
1100 loses -$2,674.46, both with 0/12 signs. Priorities 900,950,1150 and 1200
lose between -$4.9k and -$7.6k; high priorities also increase Cow churn above
16 purchases while reducing Milk. Close Animals V27 without TRAIN25,
Validation or Holdout. V31 remains champion.

## Animals V28 — Fertilizer-collection ablation preregistration

**HYPOTHESIS.** V31 collects roughly 205 units of Cow Fertilizer per agent-side
and earns about $12.1k from it, but this also consumes roughly 205 explicit
collection actions plus movement. The accounting value does not establish the
causal value of the branch; avoiding collection may free enough labor to
improve Milk and crop execution.

**INTERVENTION.** Keep frozen V31 fixed and compare only
`ENABLE_FERTILIZER_COLLECTION = True` (exact control) against `False` on
virgin TRAIN12 224000–224011, both seats, 12 workers and targeted animal
telemetry. `False` skips only creation of `COLLECT_FERTILIZER` tasks. Cows still
produce Fertilizer, application remains disabled, and sales, Milk, feed, care,
land, crops, workers and all market policy remain unchanged. Reserve TRAIN25
224000–224024, Validation 225000–225049 and Holdout 226000–226099.

**FALSIFICATION/SELECTION.** Disabled collection advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. Because this is binary, a passing candidate proceeds
directly to TRAIN25 confirmation; a failing candidate closes the line. The
enabled control must reproduce V31 exactly. Validation and Holdout remain
closed.

## Animals V28 — TRAIN12 result and rejection

Disabling Fertilizer collection is catastrophic on TRAIN12 224000–224011:
-$18,396.25 paired mean, -$18,390.60 trimmed mean, -$18,682.50 median,
-$18,974.10 LCB95 and 0/12 signs. The candidate saves about 148 MOVE and 212.5
collection actions per game-side and increases Milk revenue by roughly $254,
but forfeits about $12,257 own Fertilizer revenue and improves the rival's
market realization. Close Animals V28 without TRAIN25, Validation or Holdout;
V31 remains champion.

## Market V17 — Fertilizer sale-reserve preregistration

**HYPOTHESIS.** V31 reserves three Fertilizer units until the final three days,
an inherited rule whose original application use is disabled. Collection is
now proven essential, but the reserve may delay cash or alter price impact
without providing operational value.

**INTERVENTION.** Add only `FERTILIZER_SELL_RESERVE = 3` and vary
`0,1,2,3,4,6,9` on virgin TRAIN12 227000–227011 versus frozen V31, both seats,
12 workers and targeted revenue telemetry. Reserve 3 must reproduce V31
exactly. Collection cadence, sale cadence/batch, Cow policy and every other V31
setting remain fixed. Reserve TRAIN25 227000–227024, Validation 228000–228049
and Holdout 229000–229099.

**FALSIFICATION/SELECTION.** A changed reserve advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. Resolve immediate neighbors around a promising maximum
or extend a winning upper boundary before TRAIN25. Validation and Holdout
remain closed.

## Market V17 — initial TRAIN12 result and TRAIN25 preregistration

Reserve 0 is the resolved natural-boundary winner on TRAIN12 227000–227011 at
+$232.29 paired mean, +$212.40 trimmed mean, +$211 median, +$192.84 LCB95 and
12/0 signs. Reserves 1 and 2 remain positive but step down to +$155.17 and
+$78.21; control 3 is exact, while 4,6,9 lose -$78.46, -$271.50 and -$808.12.
The nearly monotonic response shows that retaining otherwise unusable
Fertilizer destroys sale value; 0 is a closed lower boundary and needs no fine
grid. Lock reserve 0 CSV at SHA-256
`B6D21D4C911760356372A41F95D96A1310C1747EFFD3F308028AF6B9764547CC`.
Reuse 227000–227011 and execute only 227012–227024. Advance only if paired
mean, trimmed mean and median stay positive and positive seeds exceed negative;
LCB95 > 0 is strong. Validation and Holdout remain closed.

## Market V17 — TRAIN25 result and Validation preregistration

Reserve 0 passes TRAIN25 227000–227024 at +$107.84 paired mean, +$211.59
trimmed mean, +$211 median and 24/1 signs. One extreme negative seed moves the
LCB95 to -$116.07, but positive LCB was explicitly only a strong-signal marker,
not the TRAIN gate. Lock the combined CSV at SHA-256
`31DEB1CB13079A87AA599CE681DDE3A9EB61EFCCDDF2321E194E07B0AF50D4E9`.
Run the sole unchanged reserve 0 once on virgin Validation 228000–228049
versus frozen V31, both seats, 12 workers and no telemetry. Advance only if
LCB95, paired mean, trimmed mean and median are positive, positive seeds exceed
negative, and game win rate exceeds 50%. Holdout remains closed.

## Market V17 — Validation result and Holdout preregistration

Reserve 0 passes virgin Validation 228000–228049 at +$211.52 paired mean and
trimmed mean, +$211 median, +$210.69 LCB95, 50/0 signs and 91% game win rate.
Run the sole unchanged candidate once on virgin Holdout 229000–229099 versus
frozen V31, both seats, 12 workers and no telemetry. Promote only if all six
criteria pass; do not alter the reserve from Holdout.

## Market V17 — Holdout result and Baseline V32 promotion

Reserve 0 passes virgin Holdout 229000–229099 at +$249.31 paired mean,
+$218.20 trimmed mean, +$211 median, +$186.63 LCB95, 100/0 signs and 92% game
win rate. Promote only `FERTILIZER_SELL_RESERVE = 0` over frozen V31, keeping
collection enabled and every other policy fixed. Preserve V31, regenerate
`submission.py` and freeze `baselines/baseline_v32.py`; both are byte-identical
at SHA-256
`D2D6324515BD1C0584CDD9AE2E399D647258B89A7D669268267BC7E229563AC5`.
All 43 tests pass and modular versus frozen V32 is exact on reused Holdout
seeds 229000–229001.

## Animals V29 — Fertilizer collection-priority preregistration

**HYPOTHESIS.** Fertilizer collection is causally essential, but its inherited
priority 500 has never been calibrated. It currently sits below HARVEST, CARE
and Wheat pickup and above placement/planting, so changing only this tier may
improve collection timing without removing output.

**INTERVENTION.** Keep frozen V32 fixed and vary only `P_COLLECT_FERT =
300,400,450,500,550,600,650,700,800` on virgin TRAIN12 230000–230011, both
seats, 12 workers and targeted animal telemetry. Priority 500 must reproduce
V32 exactly. Reserve TRAIN25 230000–230024, Validation 231000–231049 and
Holdout 232000–232099.

**FALSIFICATION/SELECTION.** A changed priority advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. Resolve immediate neighbors around a promising maximum or
a winning boundary before TRAIN25. Validation and Holdout remain closed.

## Animals V29 — TRAIN12 result and rejection

No changed collection priority passes TRAIN12 230000–230011. Priority 450 is
the only positive-mean point at +$234.67 and +$166.80 trimmed, but its median
is -$21 with 6/6 signs and LCB95 -$268.86. Priority 600 has positive trimmed
mean/median but -$291 mean and -$1,452.25 LCB95. All remaining tiers are
clearly negative. Close Animals V29 without TRAIN25, Validation or Holdout;
priority 500 and Baseline V32 remain.

## Animals V30 — normal animal-HARVEST priority preregistration

**HYPOTHESIS.** Animal and ongoing-crop harvests inherit the same normal
priority 650 even though Cow Milk can accumulate to six units and full storage
already escalates to priority 800. A lower animal-only priority may batch Milk
and save travel/actions; a higher priority may realize and sell Milk earlier.

**INTERVENTION.** Add `P_ANIMAL_HARVEST = 650` and use it only for animal
yield below the existing full-storage threshold. Vary
`300,400,500,550,600,650,700,750,800` on virgin TRAIN12 233000–233011 versus
frozen V32, both seats, 12 workers and targeted animal telemetry. Priority 650
must exactly reproduce V32; crop priorities and full animal priority 800 stay
fixed. Reserve TRAIN25 233000–233024, Validation 234000–234049 and Holdout
235000–235099.

**FALSIFICATION/SELECTION.** A changed priority advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. Resolve immediate neighbors or a boundary before TRAIN25.
Validation and Holdout remain closed.

## Animals V30 — initial TRAIN12 result and upper-grid preregistration

Normal animal-HARVEST priority 800 is the upper-bound winner at +$370.42
paired mean, +$172.20 trimmed mean, +$160 median, -$93.01 LCB95 and 10/2
signs. Priority 750 also passes more weakly at +$270.21 mean and 7/5 signs;
700 fails robust metrics and all priorities below control are neutral or
negative. Do not select the edge value. Reuse exact control 650 and existing
800, and execute only 850,900,1000,1100,1200 on the same TRAIN12
233000–233011. Full-storage priority remains fixed at 800 even when normal
priority exceeds it; empirical reward decides whether that ordering is useful.
Resolve the maximum or plateau before TRAIN25. Validation and Holdout remain
closed.

## Animals V30 — upper-grid result and TRAIN25 preregistration

Priority 800 remains first after expanding through 1200. Immediate neighbors
750 and 850 are lower; 900 passes but is lower than 800 in mean, trimmed mean,
median and signs, while 1000–1200 degrade further. This resolves 800 as an
interior operational maximum rather than an untested boundary. Lock its
TRAIN12 CSV at SHA-256
`D94EF3C6C04D2E4B1B39C0248C692E13B57537121CA995B2FC63AB98CE8847F8`.
Advance only priority 800 to TRAIN25, reusing 233000–233011 and executing only
233012–233024. It advances only with positive paired mean, trimmed mean and
median and positive signs exceeding negative; LCB95 > 0 is strong. Validation
and Holdout remain closed.

## Market V13 — initial TRAIN12 result and fine-grid preregistration

Interval 12 is a strong interior winner at +$661.12 paired mean, +$678.15
trimmed mean, +$763.75 median, +$382.81 LCB95 and 10/2 signs. Interval 4 passes
weakly, 8 is weaker, 24 fails trimmed mean, and intervals 1–3 are negative.
Before TRAIN25, resolve only intervals 10,11,13,14,16 on the same TRAIN12
200000–200011, reusing exact control 6 and interval 12. Keep phase 0, buffer 2
and every other V30 setting fixed. Validation and Holdout remain closed.

## Market V13 — fine-grid result and TRAIN25 preregistration

Interval 12 remains first at +$661.12 mean and +$382.81 LCB95; interval 13 is
the only close strong neighbor at +$606.08 mean and +$259.72 LCB95. Intervals
10,14,16 are weak and 11 is negative. Lock and advance only 12 and 13, reusing
200000–200011 and executing only 200012–200024. If both remain strong and their
direct paired CI is inconclusive, select interval 12 for its stronger TRAIN12
signal and smaller change from control 6. Validation and Holdout remain closed.

## Workers V12 — TRAIN12 result and rejection

Every staged bridge floor fails. Floor 4 is closest to control but still has
-$100.21 paired mean, -$153.50 trimmed mean, -$237 median, -$627.25 LCB95
and 6/6 signs. Floors 5–8 lose between -$814.50 and -$4,176.46 paired mean.
Close Workers V12 without TRAIN25, Validation or Holdout; leave the new
diagnostic parameter at its exact no-op default 1.

## Market V12 — V30-aware feed-Wheat buffer preregistration

**HYPOTHESIS.** Buffer 2 was last calibrated under V24 before mature capacity
rose to 16 Cows and before V30 advanced that capacity from day 15 to day 12.
The larger earlier herd changes feed demand and may shift the optimal insurance
stock despite the unchanged six-hour purchase cadence.

**INTERVENTION.** Keep every V30 policy fixed and vary only
`ANIMAL_FEED_WHEAT_BUFFER = 0,1,2,3,4` on virgin TRAIN12 197000–197011 versus
frozen V30, both seats, 12 workers and no telemetry. Buffer 2 must reproduce
V30 exactly.

**FALSIFICATION/SELECTION.** A changed buffer advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. Extend a boundary only if it wins robustly. Advance at
most two candidates to TRAIN25 197000–197024. Validation 198000–198049 and
Holdout 199000–199099 remain closed.

## Market V12 — TRAIN12 result and rejection

Buffer 1 has +$481.88 paired mean but fails robustness with -$14.75 median,
-$589.11 LCB95 and 6/6 signs. Buffers 3 and 4 lose -$5,466.71 and -$9,194.17;
buffer 0 collapses by -$49,609.96. Buffer 2 remains the sharp robust point.
Close Market V12 without TRAIN25, Validation or Holdout.

## Market V13 — V30-aware feed-purchase cadence preregistration

**HYPOTHESIS.** The promoted six-hour cadence was selected before V30 moved a
16-Cow herd to day 12. More frequent smaller replenishments may now reduce
missed feeding without changing target stock or crop allocation.

**INTERVENTION.** Keep every V30 setting fixed, including feed buffer 2 and
phase 0, and vary only `ANIMAL_FEED_PURCHASE_INTERVAL_HOURS =
1,2,3,4,6,8,12,24` on virgin TRAIN12 200000–200011 versus frozen V30, both
seats, 12 workers and no telemetry. Interval 6 must reproduce V30 exactly.

**FALSIFICATION/SELECTION.** A changed interval advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. Advance at most two resolved candidates to TRAIN25
200000–200024. Validation 201000–201049 and Holdout 202000–202099 remain
closed.

## Animals V21 — TRAIN12 rejection

Capacity 16 remains the exact maximum on TRAIN12 179000–179011. Capacity 17
loses -$705.33 paired mean with 3/9 signs, capacity 18 loses -$1,088.42 with
0/12 and capacity 20 loses -$2,672.12 with 0/12. Capacities 14 and 15 are also
strongly negative. No changed point passes the preregistered TRAIN gate; close
Animals V21 without opening TRAIN25, Validation 180000–180049 or Holdout
181000–181099.

## Crops V2 — V29-aware feed-Wheat-score preregistration

**HYPOTHESIS.** Wheat score weight 1.60 was selected under a 13-Cow,
seven-worker policy. V29 now targets 16 Cows with eight late workers and its
reused-seed radiography still buys about $3,946 of Wheat, so the optimal balance
between growing feed and buying it may have shifted.

**INTERVENTION.** Keep every V29 setting fixed and vary only
`ANIMAL_FEED_WHEAT_SCORE_WEIGHT = 1.40,1.50,1.55,1.60,1.65,1.70,1.80,2.00`
on virgin TRAIN12 182000–182011 versus frozen V29, both seats, 12 benchmark
workers and no telemetry. Weight 1.60 must reproduce V29 exactly.

**FALSIFICATION/SELECTION.** A changed weight advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. Resolve missing immediate neighbors around a promising
maximum, then advance at most two candidates to TRAIN25 182000–182024.
Validation 183000–183049 and Holdout 184000–184099 remain closed.

## Crops V2 — TRAIN12 rejection

No changed feed-Wheat weight passes TRAIN12 182000–182011. Weights 1.80 and
2.00 have weak +$525.71/+528.58 paired means, but both have zero median, only
4/2/6 signs and negative LCB95. Values 1.40–1.70 are neutral or negative.
Close Crops V2 without opening TRAIN25, Validation or Holdout; retain 1.60.

## Animals V22 — V29-aware Cow-purchase-horizon preregistration

**HYPOTHESIS.** V29 targets 16 Cows but admits purchases until only nine days
remain. The expanded herd enters gradually, so its last Cows may not recover
their purchase, feed and task costs before game end.

**INTERVENTION.** Keep every V29 setting fixed and vary only
`COW_MIN_DAYS_LEFT_TO_BUY = 7,8,9,10,11,12,13,15` on virgin TRAIN12
185000–185011 versus frozen V29, both seats, 12 workers and targeted animal
telemetry. Horizon 9 must reproduce V29 exactly.

**FALSIFICATION/SELECTION.** A changed horizon advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. Resolve immediate neighbors around a promising maximum,
then advance at most two candidates to TRAIN25 185000–185024. Validation
186000–186049 and Holdout 187000–187099 remain closed.

## Animals V22 — initial TRAIN12 result and breakpoint preregistration

Horizons 7 through 13 all reproduce V29 exactly: all buy/live diagnostics are
16/16 Cows and every paired margin is zero. Horizon 15 crosses a discrete
threshold, leaves the herd at 8/8 and loses -$12,276.17 paired mean with 0/12
signs. Execute only missing immediate breakpoint neighbor 14 on the same
TRAIN12 185000–185011, reusing control 9. No new seeds or Validation may open.

## Animals V6 — TRAIN25 result and pre-registered Validation

Capacity 7 remains strong on full TRAIN25: +$1,122.90 mean, +$1,014.26
trimmed, +$696.50 median, +$36.41 LCB95 and 16/9 signs. Capacity 8 gives
+$951.28 mean but -$7.91 LCB95, also with 16/9 signs. Direct `PM(7)-PM(8)` is
+$171.62 with CI95 [-$1,026.57, +$1,369.81] and 13/0/12 signs. Only capacity 7
meets the strong rule and is locked; capacity 8 closes.

Run only `MAX_COWS=7` on Validation 30000–30049 against frozen V7, both seats,
12 workers and no telemetry. Pass to Holdout only if LCB95, paired mean,
trimmed mean and median are positive, positive signs exceed negatives and game
win rate exceeds 50%. No Cow parameter may be adjusted from Validation.

## Animals V6 — Validation result and pre-registered Holdout

Capacity 7 passes every Validation criterion on 30000–30049: +$1,359.91 mean,
+$1,409.66 trimmed, +$1,463.25 median, +$582.78 LCB95, 39/11 signs and 70.00%
win rate. Run exactly this policy on Holdout 31000–31099 versus frozen V7,
both seats, 12 workers and no telemetry. Promote only if all six criteria pass;
otherwise V7 remains champion. Capacity 8 and all Cow tuning remain closed.

## Animals V6 — Holdout result and Baseline V8 promotion

Capacity 7 passes Holdout 31000–31099 at +$1,172.14 paired mean, +$1,174.07
trimmed, +$1,063.75 median, +$553.58 LCB95, 66/34 signs and 66.00% win rate.
Promote Baseline V8 as V7 with `MAX_COWS = 7`; Cow day 8, priority 1050 and
all other strategy settings remain unchanged. `baselines/baseline_v7.py`
remains frozen at `19CE6B11...FE66F18`. New `baselines/baseline_v8.py` and
`submission.py` are byte-identical with SHA-256
`8197BA51D37A18C6A643262130FE808FB07B15EEDD61A51D48ABA0E584024BC4`.
All 34 tests pass and the modular-vs-V8 smoke on reused 29000–29002 has zero
paired margin on every seed.

V8 TRAIN12 telemetry buys 8.125 Cows for a maximum of seven, a 1.125
replacement proxy. Relative to five Cows it adds about 10.96 Milk and 2.88
Fertilizer, with +$3,500.74 Milk revenue and +$3,749.42 Wheat spend. This makes
late replacement horizon the next isolated uncertainty.

## Animals V7 — pre-registered Cow purchase-horizon grid

**HYPOTHESIS.** Some V8 replacement Cows bought near the existing nine-day
horizon may not recover purchase, feed and action costs. Raising only the
minimum days-left requirement can retain the initial day-15 herd while avoiding
unprofitable late replacements.

Add `COW_MIN_DAYS_LEFT_TO_BUY = 9`, default nine, affecting only Cow market
purchases; pasture construction, existing Cow care and all V8 behavior remain
unchanged. Run thresholds 9 (exact control), 10, 11, 12, 13, 14 and 15 on
virgin TRAIN12 32000–32011, both seats, versus frozen V8 with targeted
telemetry. Control must reproduce V8 per seed. Promising/strong and boundary
rules remain unchanged; at most two thresholds may advance to TRAIN25
32000–32024. Validation 33000–33049 and Holdout 34000–34099 remain closed.

## Animals V7 — TRAIN12 result and rejection

The exact V8 control horizons 9, 10 and 11 are identical on every seed.
Threshold 12 changes only two seeds and is inconclusive: +$28.54 paired mean,
+$3.45 trimmed mean, $0 median, -$21.57 LCB95 and 2/0/10 signs. Thresholds
13 and 14 are clearly negative (-$1,566.25 and -$1,764.83 mean), while 15
removes the Cow branch and collapses to -$10,409.71. No threshold satisfies
the promising filter, so Animals V7 is rejected without TRAIN25, Validation or
Holdout. Baseline V8 remains champion.

## Workers V3 — pre-registered late animal-phase hiring grid

**HYPOTHESIS.** V8's seven-Cow herd may make the normal post-day-8 cap of four
workers an action bottleneck. Extra workers from day 15 could increase timely
FEED, CARE, Milk harvest and Fertilizer collection without disturbing the
promoted days-4–8 Melon pipeline.

Add `ANIMAL_PHASE_HIRE_FLOOR = 1`, default one, applied only from day 15 while
the existing `days_left >= 2` hire guard remains in force. Test floors 1 (exact
V8 control), 4, 5, 6, 7 and 8 on virgin TRAIN12 seeds 35000–35011, both seats,
against frozen V8 with 12 benchmark workers. Record paired mean, trimmed mean,
median, LCB95 and signs plus targeted full-run worker/animal diagnostics.

A variant is promising only if mean, trimmed mean and median are positive and
positive seeds exceed negative seeds; LCB95 > 0 is strong. If the winner is the
upper boundary, expand upward on the same TRAIN12 before confirmation. If an
interior maximum or robust plateau appears, advance at most two candidates to
TRAIN25 35000–35024. Floors that merely hire more without improving paired
reward do not advance. Validation 36000–36049 and Holdout 37000–37099 remain
closed.

## Workers V3 — TRAIN12 result and TRAIN25 confirmation rule

Floor 5 is the interior maximum: +$2,939.08 paired mean, +$2,894.05 trimmed,
+$2,538.75 median, +$1,810.56 LCB95 and 11/1 signs. Floor 6 is the only robust
neighbor at +$2,270.42 mean, +$2,208.70 trimmed, +$2,654.00 median, +$425.98
LCB95 and 8/4 signs. Floor 4 has a zero median and fails the promising filter;
floors 7 and 8 degrade to +$630.92 and -$487.71 with negative medians and
LCBs. The upper boundary is therefore closed.

The diagnostics show diminishing returns rather than a continuing capacity
gain. Floor 5 raises Milk revenue to $19,181.39 from the control's $18,096.66.
At floors 6, 7 and 8, Milk revenue falls while Wheat product spend rises from
$11,834.25 to $12,896.29, $13,089.92 and $13,422.58. Only floors 5 and 6
advance to TRAIN25. Reuse locked 35000–35011 results and run only virgin seeds
35012–35024 without telemetry.

Before seeing the additional seeds, define `D = PM(5)-PM(6)`. If both remain
strong and CI95(D) excludes zero, select the favored floor. If only one remains
strong, select it. If both remain strong and D is inconclusive, select floor 5:
it is the smaller intervention, the TRAIN12 maximum by mean/trimmed/LCB95 and
avoids the observed extra Wheat feedback. Validation 36000–36049 remains
closed.

## Workers V3 — TRAIN25 result and pre-registered Validation

Floor 5 confirms at +$2,612.00 paired mean, +$2,598.39 trimmed, +$2,231.00
median, +$1,764.18 LCB95 and 22/3 signs. Floor 6 remains positive but weaker:
+$1,587.10 mean, +$1,505.26 trimmed, +$1,257.50 median, +$341.65 LCB95 and
16/9 signs. Direct `PM(5)-PM(6)` is +$1,024.90 with median +$1,103.50,
CI95 [+$166.46, +$1,883.34] and 19/0/6 signs. The pre-registered direct rule
therefore selects floor 5; floor 6 is closed.

Run only `ANIMAL_PHASE_HIRE_FLOOR = 5` on virgin Validation seeds
36000–36049, both seats, against frozen V8 with 12 workers and no telemetry.
Advance to Holdout only if LCB95 > 0, paired mean, trimmed mean and median are
positive, positive seeds exceed negative seeds and game win rate exceeds 50%.
No other floor or late-hiring variant may use this Validation block, and
Holdout 37000–37099 remains closed until the result passes every criterion.

## Workers V3 — Validation result and pre-registered Holdout

The single floor-5 candidate passes Validation at +$3,084.33 paired mean,
+$3,052.67 trimmed, +$2,391.00 median, +$2,358.43 LCB95, 49/1 signs and
75.00% game win rate. It advances unchanged to one Holdout evaluation on
virgin seeds 37000–37099, both seats, against frozen V8 with 12 workers and no
telemetry.

Promote only if Holdout has LCB95 > 0, positive paired mean, trimmed mean and
median, more positive than negative seeds and game win rate > 50%. No parameter
may be changed after seeing Holdout. If every criterion passes, Baseline V9 is
exactly V8 plus `ANIMAL_PHASE_HIRE_FLOOR = 5` from day 15; otherwise V8 remains
champion and this Holdout cannot tune another late-hiring variant.

## Workers V3 — Holdout result and Baseline V9 promotion

The unchanged floor-5 candidate passes Holdout 37000–37099 at +$3,537.66
paired mean, +$3,502.29 trimmed, +$3,377.75 median, +$2,931.05 LCB95,
92/8 signs and 68.50% game win rate. Promote Baseline V9 as V8 plus
`ANIMAL_PHASE_HIRE_FLOOR = 5` from day 15. All other settings remain unchanged.

`baselines/baseline_v8.py` remains frozen at `8197BA51...024BC4`.
`baselines/baseline_v9.py` and `submission.py` are byte-identical with SHA-256
`62049B539FBC9D9DE65EA18B714C7FEA87B7D319070F50C03F189E5001AD3439`.
All 35 tests pass, and the modular-vs-V9 smoke on reused seeds 35000–35002 has
zero paired margin on every seed. Workers V3 is closed; its data cannot tune
the next intervention.

## Baseline V9 radiography and Workers V4 preregistration

Opened TRAIN12 telemetry shows V9 adds about 24–27 available and used actions
per day from day 15 through 28. The immediate day-15 cash delta is -$187, but
turns positive by day 17, reaches +$904 by day 22 and +$3,409 by day 25. The
Milk-revenue delta appears later (+$2,071 by day 25). Extra work is initially
dominated by MOVE and CARE, while productive tiles rise only about one to two.
This suggests the size-five floor is useful but leaves its exact onset open.

**Workers V4 hypothesis.** Starting the promoted floor slightly before the
first live Cows may prepare the pipeline; starting later may avoid low-value
pre-animal work. Add `ANIMAL_PHASE_HIRE_MIN_DAY = 15`, default 15 and affecting
only the already-promoted floor 5. Test days 11, 13, 14, 15 (exact V9 control),
16, 17 and 19 on virgin TRAIN12 38000–38011, both seats, versus frozen V9 with
12 workers and targeted telemetry. Every other V9 setting remains fixed.

Promising requires positive mean, trimmed mean and median plus more positive
than negative seeds; LCB95 > 0 is strong. An endpoint winner expands once on
the same TRAIN12; otherwise at most two robust neighboring days advance to
TRAIN25 38000–38024. Validation 39000–39049 and Holdout 40000–40099 remain
closed.

## Workers V4 — initial TRAIN12 result and lower-bound expansion

Day 15 reproduces frozen V9 exactly. Day 11 is the only promising alternative,
but weakly: +$497.42 paired mean, +$493.95 trimmed, +$248.50 median, -$441.00
LCB95 and 7/5 signs. Days 13, 14, 16, 17 and 19 fail the filter; day 19 loses
-$1,125.38. Because day 11 is the tested lower boundary, expand once on the
same TRAIN12 to days 9 and 10. Earlier values are behaviorally identical to day
9 because the promoted Melon floor 7 already dominates through day 8. Reuse
all existing variants and open no additional seeds. Only a robust interior
maximum or plateau may advance to TRAIN25.

## Workers V4 — lower expansion result and rejection

The lower expansion rejects the onset axis. Day 9 gives -$460.25 paired mean,
-$409.20 trimmed, -$554.25 median and 5/7 signs; day 10 gives -$986.71,
-$976.75, -$761.75 and 3/9. Day 11 remains a weak isolated peak with negative
LCB95 and no supporting neighbor. No candidate advances to TRAIN25, and V9
keeps onset day 15.

## Workers V5 — pre-registered late-floor end-day grid

**HYPOTHESIS.** V9's fifth worker remains forced through day 27. Its benefit is
established by day 25, while opened telemetry shows the final Wheat-spend delta
turning sharply positive. Ending forced hiring earlier may retain the Milk
pipeline while avoiding late seed/feed feedback and low-value movement.

Add `ANIMAL_PHASE_HIRE_MAX_DAY = 27`, default 27 and exactly equivalent to V9
because the existing `days_left >= 2` guard already stops later hires. Keep
floor 5 and onset day 15 fixed. Test end days 20, 22, 24, 25, 26 and 27 (exact
control) on virgin TRAIN12 41000–41011, both seats, versus frozen V9 with 12
workers and targeted telemetry. No other logic changes.

Promising/strong rules remain positive mean, trimmed and median, majority
positive signs and LCB95 > 0 for strong signal. A boundary winner expands once
on the same TRAIN12; otherwise at most two robust neighbors advance to TRAIN25
41000–41024. Validation 42000–42049 and Holdout 43000–43099 remain closed.

## Workers V5 — TRAIN12 result and rejection

Every shortened window is negative. End days 20, 22 and 24 give -$555.54,
-$370.71 and -$165.00 paired mean. Cutting only day 27 is also harmful: end
day 26 gives -$426.54, -$424.85 trimmed, -$309.50 median and 0/12 signs; end
day 25 gives -$689.08 and 0/12. Day 27 exactly reproduces V9. No variant meets
the promising filter, so TRAIN25, Validation and Holdout remain unopened. V9
keeps its effective 15–27 window.

## Land V4 — pre-registered V9-aware first-expansion grid

**HYPOTHESIS.** Land V3 was evaluated before the promoted days-4–8 and
days-15–27 worker floors. V9 creates substantially more action capacity and may
change when the second quadrant becomes valuable. Re-evaluating the existing
productive-tile gate against frozen V9 is therefore a new interaction test,
not reuse of the old V4 result.

Keep all V9 settings fixed and test
`FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = 0, 8, 12, 14, 16, 18, 20, 22, 24, 26`
on virgin TRAIN12 seeds 44000–44011, both seats, with 12 workers and cheap land
diagnostics only. Threshold 0 must reproduce V9 exactly; 26 is the practical
never-expand endpoint. Record paired statistics, expansion rate/day, tiles and
cash at purchase, peak productive tiles and MOVE count.

Promising requires positive mean, trimmed and median with majority positive
signs; LCB95 > 0 is strong. A boundary winner expands once on the same TRAIN12;
otherwise at most two or three values from a robust plateau advance to TRAIN25
44000–44024. Validation 45000–45049 and Holdout 46000–46099 remain closed.

## Land V4 — initial TRAIN12 result and endpoint refinement

V9 changes the land result decisively. Threshold 26, practical no expansion,
gives +$6,718.17 paired mean, +$6,584.20 trimmed, +$6,645.50 median,
+$4,213.42 LCB95 and 12/0 signs. Threshold 24 is also strong at +$5,425.46,
+$5,032.95, +$5,668.50, +$3,088.35 and 12/0, expanding in only 16.7% of
games. Threshold 20 is positive (+$3,337.08, +$1,027.45 LCB95, 9/3), while
22 is unstable and lower thresholds mostly change few seeds.

Because 26 is the practical upper endpoint and 24 is its robust neighbor, run
only threshold 25 on the same TRAIN12 to map the last discontinuity. Reuse all
existing results and open no new seeds. Then advance at most the robust two or
three policies around 24–26 to TRAIN25 under a direct paired comparison.

## Land V4 — endpoint refinement and TRAIN25 confirmation rule

Threshold 25 joins the robust endpoint plateau at +$5,617.75 paired mean,
+$5,263.70 trimmed, +$5,441.00 median, +$3,178.45 LCB95 and 12/0 signs; it
expands in 12.5% of games. Only thresholds 24, 25 and 26 advance to TRAIN25.
Lock 44000–44011 and execute only virgin 44012–44024 with the same cheap land
diagnostics.

Compare all three directly by seed. If a direct CI95 excludes zero, prefer the
statistically favored robust policy. If all remain strong and their direct
comparisons are inconclusive, select threshold 26: it is the simplest explicit
no-expansion policy and already leads TRAIN12 mean, trimmed mean, median and
LCB95. A lower threshold may win only through the preregistered direct or
robustness criteria, not by inspecting future Validation. Validation remains
closed.

## Land V4 — TRAIN25 result and pre-registered Validation

Threshold 26 confirms at +$5,925.72 paired mean, +$5,867.17 trimmed,
+$5,997.00 median, +$4,222.84 LCB95 and 24/1 signs. Thresholds 25 and 24 also
remain strong (+$5,159.10 and +$5,018.04), but direct `PM(26)-PM(25)` is
+$766.62 with CI95 [+$133.27, +$1,399.97], and `PM(26)-PM(24)` is +$907.68
with CI95 [+$246.07, +$1,569.29]. The preregistered rule selects threshold 26;
24 and 25 are closed.

Run only threshold 26, the explicit no-first-expansion policy, on virgin
Validation 45000–45049, both seats, against frozen V9 with 12 workers and no
telemetry. Advance to Holdout only if LCB95 > 0, paired mean, trimmed and median
are positive, positive seeds exceed negatives and game win rate exceeds 50%.
No land variant may use this block and Holdout remains closed until all criteria
pass.

## Land V4 — Validation result and pre-registered Holdout

Threshold 26 passes Validation at +$5,020.93 paired mean, +$4,852.48 trimmed,
+$4,122.50 median, +$3,591.93 LCB95, 47/3 signs and 88.00% game win rate.
Evaluate this unchanged no-first-expansion policy once on virgin Holdout
46000–46099, both seats, against frozen V9 with 12 workers and no telemetry.

Promote only if LCB95 > 0, paired mean, trimmed and median are positive,
positive seeds exceed negatives and game win rate exceeds 50%. No adjustment
is permitted. Passing creates Baseline V10 as V9 with first and third land
expansions both disabled; failure leaves V9 champion.

## Land V4 — Holdout result and Baseline V10 promotion

The unchanged no-expansion candidate passes Holdout 46000–46099 at +$5,446.17
paired mean, +$5,478.63 trimmed, +$4,813.75 median, +$4,454.73 LCB95,
92/8 signs and 87.50% win rate. Promote Baseline V10 as V9 with
`FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = 26`; both expansions are disabled.
`baselines/baseline_v9.py` remains frozen at `62049B53...AD3439`.
`baselines/baseline_v10.py` and `submission.py` are byte-identical with SHA-256
`784C80DF3F2936ED8FADADD7498256078C5D89076AE646376ED20CE362C56336`.
All 35 tests pass and the modular-vs-V10 smoke on reused 44000–44002 is exact.

## Animals V8 — pre-registered V10-aware Cow-capacity grid

**HYPOTHESIS.** V10 permanently restricts the farm to 25 tiles. The promoted
seven Cows now consume 28% of total capacity and may crowd out high-value crops;
their capacity optimum was selected before this land change. Re-test only
`MAX_COWS = 3,4,5,6,7,8`, with 7 as exact V10 control, on virgin TRAIN12
47000–47011, both seats, against frozen V10 with 12 workers and targeted animal
telemetry. All land, worker, crop and animal-timing settings remain fixed.

Promising requires positive mean, trimmed and median plus majority positive
signs; LCB95 > 0 is strong. Capacity 8 as an upper winner expands once; an
interior maximum advances with at most one robust neighbor to TRAIN25
47000–47024. Validation 48000–48049 and Holdout 49000–49099 remain closed.

## Animals V8 — initial TRAIN12 result and one upper extension

The exact `MAX_COWS = 7` control reproduces frozen V10 seed by seed. Reducing
capacity is decisively harmful: capacities 3–6 are all negative, with capacity
6 already at -$2,165.75 paired mean and 0/12 positive seeds. Capacity 8 is the
upper-grid winner at +$573.96 paired mean, +$535.60 trimmed mean, +$423.00
median, +$333.31 LCB95 and 12/0 signs. It adds roughly one live Cow, +$820 of
Milk revenue and +$972 of Wheat spend relative to control.

Because 8 is the pre-registered upper winner, make the single allowed sparse
extension on the same TRAIN12 only to `MAX_COWS = 9,10,12,14,16`, reusing the
exact control and all completed values 3–8. This range must close the upper
search: after it, advance at most the best robust interior value and one
adjacent/plateau neighbor to TRAIN25; prefer the smaller capacity if their
direct paired comparison is inconclusive. Do not open Validation or Holdout.

## Animals V8 — pre-registered TRAIN25 confirmation

The sparse extension finds a clear interior maximum at capacity 10:
+$3,617.21 paired mean, +$3,884.35 trimmed mean, +$3,869.00 median,
+$2,535.85 LCB95 and 11/1 signs. Capacity 12 falls to +$2,880.54, capacity 14
to +$2,992.92, and capacity 16 collapses to -$1,633.54. The paired comparison
also resolves the candidate set: 10−9 is +$1,347.21 with IC95
[+$693.96,+$2,000.46] and 11/1 signs; 10−12 is +$736.67 with IC95
[+$333.13,+$1,140.20] and 12/0 signs.

Advance only `MAX_COWS = 10` to full TRAIN25. Lock the 47000–47011 raw CSV at
SHA-256 `054BDB2444E7DD800DDFB50A9CB22FA01620DE400016F503CA1602321474C7BC`
and execute only virgin seeds 47012–47024, both seats, versus frozen V10 with
12 workers and no telemetry. Open Validation 48000–48049 only if full TRAIN25
retains positive paired mean, trimmed mean and median, more positive than
negative seeds, with LCB95 > 0 as a strong signal. Holdout remains closed.

## Animals V8 — TRAIN25 result and Validation pre-registration

Capacity 10 confirms on full TRAIN25: +$3,809.06 paired mean, +$3,941.89
trimmed mean, +$4,226.00 median, +$3,103.09 LCB95 and 23/2 signs. It passes the
strong filter. Run this single locked policy on virgin Validation 48000–48049,
both seats, against frozen V10 with 12 workers and no telemetry.

Pass to Holdout only if Validation has `LCB95 > 0`, paired mean, trimmed mean
and median all positive, more positive than negative seeds, and win rate above
50%. If any criterion fails, V10 remains champion and 49000–49099 stays closed.
No other Cow capacity may use Validation.

## Animals V8 — Validation result and Holdout pre-registration

The locked capacity-10 policy passes Validation convincingly: +$3,748.90 paired
mean, +$3,831.41 trimmed mean, +$4,129.00 median, +$3,244.08 LCB95, 48/2 signs
and 91.00% win rate. Run it once on virgin Holdout 49000–49099, both seats,
against frozen V10 with 12 workers and no telemetry. No parameter may change.

Promote as Baseline V11 only if Holdout has `LCB95 > 0`, positive paired mean,
trimmed mean and median, more positive than negative seeds, and win rate above
50%. Otherwise V10 remains champion and the Holdout is not reused for tuning.

## Animals V8 — Holdout result and Baseline V11 promotion

The unchanged capacity-10 policy passes Holdout 49000–49099 at +$3,979.51
paired mean, +$4,012.20 trimmed mean, +$4,269.50 median, +$3,651.03 LCB95,
97/3 signs and 93.00% game win rate. Promote Baseline V11 as V10 with
`MAX_COWS = 10`; all timing, land, worker and economic settings remain fixed.

`baselines/baseline_v10.py` remains frozen at `784C80DF...C56336`.
`baselines/baseline_v11.py` and `submission.py` are byte-identical with SHA-256
`71764DD53543990F18107E55E734A0C5AF07A430D59D28A1D4D00A0031AF6C39`.
All 35 tests pass and the modular-vs-V11 smoke on reused seeds 47000–47002 is
exact. Animals V8 is closed; its Validation/Holdout cannot tune another policy.

## Workers V6 — pre-registered V11-aware late-floor grid

**HYPOTHESIS.** The promoted late worker floor of five was optimized for seven
Cows. V11 now maintains ten Cows on the same 25 tiles, increasing recurring
FEED, CARE, Milk and Fertilizer work; the labor optimum may have shifted.

Vary only `ANIMAL_PHASE_HIRE_FLOOR = 4,5,6,7,8,9`, with 5 as exact V11
control, on virgin TRAIN12 50000–50011, both seats, against frozen V11 with 12
benchmark workers and targeted worker/animal telemetry. Keep the day 15–27
window, `MAX_COWS = 10`, crop, land and all other policy settings fixed.

Promising requires positive paired mean, trimmed mean and median plus more
positive than negative seeds; LCB95 > 0 is strong. If 9 is the upper winner,
expand once on the same TRAIN12. Otherwise advance at most the best robust
interior value and one neighbor/plateau value to TRAIN25 50000–50024, preferring
the smaller floor when a direct comparison is inconclusive. Validation
51000–51049 and Holdout 52000–52099 remain closed.

## Workers V6 — TRAIN12 result and rejection

Floor 5 reproduces V11 exactly and remains the unique maximum. Floor 4 is
catastrophic at -$10,498.50 with 0/12 signs. Floor 6 is already negative at
-$391.12 mean, -$447.10 trimmed, -$529.25 median, -$707.82 LCB95 and 4/8
signs; floors 7, 8 and 9 degrade further to -$3,289.83, -$3,965.29 and
-$4,420.21. Extra workers reduce Milk revenue rather than relieving a useful
backlog. No variant passes the promising filter, so Workers V6 closes without
TRAIN25, Validation or Holdout; V11 remains champion.

## Economy V5 — pre-registered Melon-score-weight grid

**HYPOTHESIS.** V11's 25-tile, ten-Cow policy leaves a small crop portfolio
dominated by Wheat and Melon. The global time exponent controls every crop at
once; a single relative Melon weight can test whether the current policy
systematically under- or overvalues the high-return crop without reopening
alpha or changing seed demand.

Add `MELON_SCORE_WEIGHT = 1.0`, multiplying only Melon's existing
`profit / time**2.10` score. Weight 1.0 must reproduce frozen V11 exactly.
Run weights `0.60,0.80,0.90,1.00,1.10,1.25,1.50` on virgin TRAIN12
53000–53011, both seats, against frozen V11 with 12 workers and targeted crop
telemetry. Do not change Wheat forcing, seed target, land, animals or workers.

Promising requires positive paired mean, trimmed mean and median plus more
positive than negative seeds; LCB95 > 0 is strong. A boundary winner expands
once on the same TRAIN12. Otherwise advance at most the best robust value and
one plateau neighbor to TRAIN25 53000–53024, preferring weight 1.0/less extreme
perturbation when direct evidence is inconclusive. Validation 54000–54049 and
Holdout 55000–55099 remain closed.

## Economy V5 — TRAIN12 result and rejection

Weight 1.00 reproduces V11 exactly. Weights 0.90, 1.10, 1.25 and 1.50 are also
exactly the same policy on all 12 seeds. Weight 0.60 removes Melon entirely and
collapses to -$11,761.83 with 0/12 signs. Weight 0.80 changes only three seeds
and is directionally positive (+$1,135.00 mean, +$808.60 trimmed), but has
$0 median, -$87.70 LCB95 and 3/0/9 signs. It fails the pre-registered positive
median requirement, so no weight advances to TRAIN25; Economy V5 closes and
V11 remains champion.

## Animals V9 — pre-registered V11-aware Cow-entry-day grid

**HYPOTHESIS.** Cow day 8 was selected for a seven-Cow herd. V11 must prepare
ten high-priority Pastures on the same 25 tiles before cash permits purchases
around day 14. Starting infrastructure slightly earlier may reduce entry delay;
starting too early may disrupt the days-4–8 Melon phase.

Vary only `COW_BRANCH_MIN_DAY = 4,5,6,7,8,9,10`, with day 8 as exact V11
control, on virgin TRAIN12 56000–56011, both seats, against frozen V11 with 12
workers and targeted animal telemetry. Keep capacity 10, priority 1050,
purchase horizon 9, workers, land, crops and economy fixed.

Promising requires positive paired mean, trimmed mean and median plus more
positive than negative seeds; LCB95 > 0 is strong. A winner at day 4 or 10
expands once outward on the same TRAIN12. Otherwise advance at most the best
robust day and one plateau neighbor to TRAIN25 56000–56024; if their direct
comparison is inconclusive, prefer the later day as the smaller intervention.
Validation 57000–57049 and Holdout 58000–58099 remain closed.

## Animals V9 — TRAIN12 result and TRAIN25 confirmation

Day 6 is a sharp interior maximum: +$4,527.04 paired mean, +$4,455.60 trimmed,
+$3,997.25 median, +$3,722.61 LCB95 and 12/0 signs. Its adjacent days are both
clearly harmful (day 5 -$4,928.71; day 7 -$3,743.58), so there is no unresolved
plateau. Day 6 buys and places all ten Cows on day 6 with zero replacement
proxy; control day 8 does not buy until day 14.46 on these seeds.

Advance only day 6 to full TRAIN25. Lock the 56000–56011 raw CSV at SHA-256
`38C27C94AE96B534A17A8E1556F8368FBCBB29B3B22F698860D4F5EDEDEA0E98`
and execute only virgin seeds 56012–56024, both seats, versus frozen V11 with
12 workers and no telemetry. Open Validation only if full TRAIN25 retains
positive mean, trimmed mean and median, more positive than negative seeds and
LCB95 > 0. Holdout remains closed.

## Animals V9 — TRAIN25 result and rejection

Day 6 fails the strong TRAIN25 gate despite its excellent initial sample. Full
TRAIN25 gives +$368.18 paired mean, +$705.78 trimmed mean, +$3,744.00 median,
-$2,548.32 LCB95 and 19/6 signs. Six seeds lose between roughly $7.4k and
$14.2k, so Validation remains unopened and V11 stays champion.

Diagnostic replay on the already-open failing seeds shows the mechanism: the
all-at-once day-6 branch removes about six crop tiles early. In the six bad
seeds this later costs about $9.3k of Melon revenue and is not offset by Milk;
early market prices do not distinguish good and bad seeds. Animals V9 is
closed, but it motivates a separately registered staged-capacity intervention.

## Animals V10 — pre-registered staged early-Cow capacity

**HYPOTHESIS.** A small Cow advance on day 6 can capture early Milk and
Fertilizer while preserving enough crop capacity to avoid Animals V9's Melon
collapse. The herd can then expand to V11's full ten Cows from day 8.

Add `EARLY_COW_CAPACITY = 0`. With `COW_BRANCH_MIN_DAY = 6`, cap only the
effective Cow/Pasture target before day 8; from day 8 onward restore
`MAX_COWS = 10`. Early capacity 0 must reproduce frozen V11 exactly. Test
`0,2,4,6,8,10` on virgin TRAIN12 59000–59011, both seats, against frozen V11
with 12 workers and targeted animal/crop telemetry. No other setting changes.

Promising requires positive paired mean, trimmed mean and median plus more
positive than negative seeds; LCB95 > 0 is strong. Capacity 10 is the known
all-at-once policy, not a fallback. A boundary winner expands only if a feasible
untested direction remains; otherwise advance at most the best robust interior
capacity and one plateau neighbor to TRAIN25 59000–59024, preferring the lower
capacity if direct evidence is inconclusive. Validation 60000–60049 and
Holdout 61000–61099 remain closed.

## Animals V10 — pre-registered TRAIN25 confirmation

The coarse staged grid is non-monotonic. Early capacities 2, 4 and 6 are
catastrophic, while 8 leads at +$2,484.71 paired mean, +$2,484.60 trimmed,
+$3,825.75 median and 10/2 signs; 10 is the only plateau neighbor at
+$2,326.88 mean, +$2,487.50 trimmed, +$3,691.50 median and 9/3 signs. Their
LCBs remain negative. Direct `PM(8)-PM(10)` is +$157.83 with IC95
[-$3,613.30,+$3,928.96] and 4/6/2 signs, so TRAIN12 cannot select between them.

Lock early-capacity CSVs 8 and 10 at SHA-256
`C3417207958E1FBB25E2230D3550615FC7BD692AFAD56F8FD1D1CA0AC3E41558` and
`8C4F15D9A588F50AA419489FC212CE5DF69DA5A7907E25BE891674C0A09D1BA6`.
Execute only virgin seeds 59012–59024 for those two variants, both seats,
versus frozen V11 with 12 workers and no telemetry. If both become strong and
their direct IC excludes zero, select the favored capacity; if only one is
strong, select it; if both are strong and direct evidence remains inconclusive,
select 8 as the smaller early commitment. If neither has LCB95 > 0, close the
family without Validation. Validation and Holdout remain closed meanwhile.

## Animals V3 — initial TRAIN12 result and earlier-boundary expansion

The day-15 control reproduces frozen V6 exactly. Earlier eligibility is strongly
positive and the initial winner is boundary day 9: +$5,828.96 paired mean,
+$6,287.70 trimmed mean, +$6,695.00 median, +$3,727.91 LCB95 and 11/1 signs.
Day 11 gives +$5,138.92 and day 13 +$3,798.75; delaying to day 17 or 19 is
negative. Crucially, day-9 and day-11 policies still buy their first Cow on day
15 on average. Their gain comes from preparing the high-priority pastures before
liquidity arrives, allowing first live Cows on day 15.0 instead of day 15.8.

Because 9 is the boundary, expand on the same TRAIN12 only to days 5, 7 and 8,
reusing days 9–19. This tests how much pasture preparation can overlap the
days-4–8 worker phase before it damages the crop pipeline. If day 5 remains the
best boundary, expand once more earlier on the same data; otherwise close the
coarse search and advance at most the best one or two robust days to TRAIN25.
No Validation or Holdout seed is opened.

## Animals V3 — pre-registered TRAIN25 confirmation

The early expansion finds an interior maximum at day 7: +$6,427.42 paired
mean, +$6,486.35 trimmed mean, +$6,717.00 median, +$5,361.57 LCB95 and 12/0
signs. Day 8 is the robust neighbor at +$5,762.46 mean and +$3,951.35 LCB95;
day 5 falls to +$3,494.42 because pasture work begins to interfere with the
bootstrap. The entry-day grid is now closed.

Only days 7 and 8 advance to TRAIN25. Lock their TRAIN12 raw files by SHA-256
(`D2A518E3...AA57C4` and `478C5018...FF15F2`), execute only seeds 17012–17024
without telemetry, and compare directly with `D = PM(7)-PM(8)`. If both remain
strong and direct CI excludes zero, select the favored day; if only one remains
strong, select it. If both remain strong and D is inconclusive, select day 8
under the already pre-registered later-entry rule. Validation remains closed.

## Animals V3 — TRAIN25 result and pre-registered Validation

Day 7 reaches +$6,565.18 mean, +$6,531.63 trimmed, +$6,624.00 median,
+$5,703.09 LCB95 and 25/0 signs. Day 8 reaches +$5,977.12 mean, +$5,973.43
trimmed, +$5,625.00 median, +$4,786.07 LCB95 and 24/1 signs. Direct
`PM(7)-PM(8)` is +$588.06 with CI95 [-$619.20, +$1,795.32] and 14/0/11
signs. Because D is inconclusive, the pre-registered later-entry tiebreak locks
day 8; day 7 is closed.

Run only day 8 on Validation seeds 18000–18049, both seats, against frozen V6,
12 workers and no telemetry. It passes to Holdout only if LCB95, paired mean,
trimmed mean and median are positive, positive seeds exceed negative seeds and
win rate exceeds 50%. No parameter adjustment is allowed from Validation.

## Animals V3 — Validation and Holdout result; Baseline V7 promotion

Day 8 passed Validation at +$5,379.67 paired mean, +$5,384.06 trimmed mean,
+$5,552.25 median, +$4,654.45 LCB95, 49/1 signs and 79.00% win rate. Its sole
Holdout on 19000–19099 also passes every criterion: +$5,267.73 paired mean,
+$5,353.07 trimmed mean, +$5,322.25 median, +$4,679.22 LCB95, 97/3 signs and
77.00% win rate.

Promote Baseline V7 as V6 with `COW_BRANCH_MIN_DAY = 8`; every other strategy
setting remains unchanged. `baselines/baseline_v6.py` remains frozen at
`536B02E2...FF09132`. New `baselines/baseline_v7.py` and `submission.py` are
byte-identical with SHA-256
`19CE6B11B2AFABDA5191EF01B6AAE95B2AB7935B257B15B25754A94D5FE66F18`.
The suite passes 31 tests and a smoke comparison on reused seeds 17000–17002
returns zero paired margin on every seed for modular V7 versus frozen V7.
Animals V3 is closed; its TRAIN, Validation and Holdout data cannot tune the
next intervention.

## Baseline V7 radiography and Animals V4 preregistration

On reused TRAIN12 telemetry, both day-8 V7 and day-15 V6 first buy Cows on day
15. V7 instead completes placement on day 15.00 versus 15.75, buys 5.79 versus
6.79 Cows, and cuts replacement proxy from 1.79 to 0.79. It harvests 55.21
versus 45.83 Milk and 38.58 versus 32.25 Fertilizer. The gain is therefore
early infrastructure readiness and better survival/continuity, not earlier cash
purchase.

**Animals V4 hypothesis.** Cow entry priority 1050 may be stronger than needed:
a lower scheduling tier could still finish the pre-built pastures by day 15
while preserving more crop work, whereas a higher tier tests whether even more
prompt logistics adds value. Vary only `P_COW_ENTRY` across the distinct task
ordering categories 800, 900, 1050 (exact V7 control), 1150 and 1250. Keep Cow
day 8, capacity 5 and all V7 behavior fixed. Run virgin TRAIN12 20000–20011,
both seats, versus frozen V7 with targeted telemetry. Priority 1050 must yield
zero paired margin per seed. Promising/strong criteria remain positive
mean/trimmed/median, majority positive signs, and positive LCB95 for strong
signal. Boundary winners expand on the same TRAIN; an interior maximum sends at
most two priorities to TRAIN25. Validation 21000–21049 and Holdout 22000–22099
remain closed.

## Animals V3 — Validation result and pre-registered Holdout

Locked day 8 passes every criterion on 18000–18049: +$5,379.67 paired mean,
+$5,384.06 trimmed mean, +$5,552.25 median, +$4,654.45 LCB95, 49/1 signs and
79.00% win rate. Run it once on Holdout 19000–19099 against frozen V6, both
seats, 12 workers and no telemetry. Promote only if the same six criteria pass;
otherwise V6 remains champion. No entry-day or Cow parameter may be adjusted.

## Animals V4 result and Economy V4 preregistration

Animals V4 is rejected on TRAIN12. Priority 1050 exactly reproduces V7;
priorities 1150 and 1250 are slightly negative with 5/7 signs, 900 loses
-$1,507.21 with 2/10 signs, and 800 collapses to -$9,421.21 with 0/12 signs
because first live Cow slips to day 18.79. The entry-priority axis is closed.

**Economy V4 hypothesis.** Applying Cow Fertilizer may consume more pickup,
movement and application actions than its crop-yield value. Add
`ENABLE_FERTILIZER_APPLICATION = True`; False removes only FERTILIZE tasks and
Fertilizer pickup for application. Cow production, collection, sales, crops and
all V7 settings remain unchanged. Run False versus frozen V7 directly on virgin
TRAIN25 23000–23024, both seats, 12 workers, with targeted telemetry. Advance
only if mean, trimmed mean and median are positive with more positive than
negative seeds; positive LCB95 is strong. Validation 24000–24049 and Holdout
25000–25099 remain closed.

## Economy V4 — TRAIN25 result and pre-registered Validation

Disabling Fertilizer application yields +$228.50 paired mean, +$230.80 trimmed
mean, +$248.50 median, +$39.44 LCB95 and 18/7 signs on 23000–23024. It passes
the pre-registered filter, though the effect is small. Run this sole candidate
on Validation 24000–24049 versus frozen V7, both seats, 12 workers and no
telemetry. Pass to Holdout only if LCB95, mean, trimmed mean and median are
positive, positive signs exceed negatives and win rate exceeds 50%.

## Economy V4 — Validation result and pre-registered Holdout

No-Fertilizer-application passes Validation at +$168.34 mean, +$169.27
trimmed, +$117.00 median, +$39.14 LCB95, 34/16 signs and 56.00% win rate. Run
this exact single policy on Holdout 25000–25099 versus frozen V7, both seats,
12 workers and no telemetry. Promote only if all six criteria pass; otherwise
V7 remains champion and this Holdout cannot tune a softer Fertilizer policy.

## Economy V4 — Holdout result; no promotion

The ablation passes Validation (+$168.34 mean, +$39.14 LCB95, 34/16 signs)
but fails the primary Holdout criterion on 25000–25099. Holdout records +$83.08
mean, +$90.92 trimmed mean, +$151.75 median, 67/33 signs and 54.00% win rate,
but LCB95 is -$30.58. Baseline V7 remains champion. Economy V4 is closed and
the Holdout cannot be used to design partial or selective Fertilizer use.

## Animals V5 — pre-registered incremental Sheep capacity grid

**HYPOTHESIS.** V7's early pasture preparation, spare land and generic animal
care/feed/harvest pipeline may support a small number of Sheep whose Wool and
Fertilizer revenue is positive at the margin after the five promoted Cows.
Sheep is not assumed to beat Cow: its base revenue rate is lower
($200/3 days versus $160/2 days) and purchase cost higher ($500 versus $400),
so only incremental capacity is tested.

**INTERVENTION.** Add `MAX_SHEEP = 0`, default zero. Positive values build only
the additional shared pastures needed beyond the five Cow slots and enable
Sheep buy/pickup/place with the already-promoted day-8 eligibility and priority
1050. Cow capacity, Cow precedence, crops, workers, land, Goose and Fertilizer
logic remain identical to V7. Run `MAX_SHEEP = 0,1,2,3,4` on virgin TRAIN12
26000–26011, both seats, versus frozen V7 with 12 workers and targeted animal
telemetry. Zero must reproduce V7 exactly per seed.

Reject if every positive capacity has non-positive mean/trimmed mean or
negative signs predominate. Promising requires positive mean, trimmed mean and
median plus more positive than negative seeds; LCB95 > 0 is strong. An upper
boundary winner expands on the same TRAIN12; otherwise at most two robust
capacities advance to TRAIN25 26000–26024. Validation 27000–27049 and Holdout
28000–28099 remain closed.

## Animals V5 result and Animals V6 preregistration

Incremental Sheep is rejected on TRAIN12. Capacity 1 gives -$2,952.42 with
1/11 signs; 2 gives -$896.54 with 6/6; 3 is closest to neutral but still fails
at -$326.04 mean, -$173.50 median and 6/6 signs; 4 gives -$1,742.04 with 4/8.
No Sheep capacity reaches the pre-registered promising filter, so TRAIN25,
Validation and Holdout remain unopened and the incremental-Sheep axis closes.

**Animals V6 hypothesis.** The promoted Cow capacity of five was selected when
pastures were eligible only on day 15. V7 moves infrastructure eligibility to
day 8 and changes placement continuity/churn, so the marginal optimum may have
shifted. Re-test only `MAX_COWS = 3,4,5,6,7,8` with V7 day 8, priority 1050,
zero Sheep and all other V7 settings fixed. Run virgin TRAIN12 29000–29011,
both seats, versus frozen V7 with targeted telemetry; capacity 5 must reproduce
V7 exactly per seed. Promising/strong rules remain positive mean, trimmed and
median, majority positive signs and LCB95 > 0 for strong signal. Boundary 8
expands upward on the same TRAIN12; otherwise at most two robust capacities
advance to TRAIN25 29000–29024. Validation 30000–30049 and Holdout
31000–31099 remain closed.

## Animals V6 — pre-registered TRAIN25 confirmation

The V7-aware capacity grid is highly discrete. Capacity 7 leads at +$1,525.63
mean, +$1,450.30 trimmed, +$996.50 median, +$99.75 LCB95 and 9/3 signs.
Capacity 8 is promising but weaker at +$438.75 mean, +$267.40 trimmed,
+$319.00 median, -$845.25 LCB95 and 7/5 signs. Capacity 6 is clearly negative
(-$1,119.46), while 3–4 also lose; the lower side is closed.

Only capacities 7 and 8 advance to full TRAIN25. Lock their TRAIN12 raws by
SHA-256 (`F74E623A...1D3C33` and `7BC75F22...BBC2DB`), execute only seeds
29012–29024 without telemetry and compare directly with `D=PM(7)-PM(8)`. If
both are strong and direct CI excludes zero, select the favored capacity. If
only one is strong, select it. If both are strong and D is inconclusive, select
7 as the minimum-capacity/declining-marginal-return tiebreak. Validation remains
closed.

## Animals V10 — TRAIN25 selection and pre-registered Validation

Staging the day-6 Cow entry avoids the catastrophic all-at-once policy seen in
Animals V9. On TRAIN25 59000–59024, early capacity 8 yields +$3,095.28 paired
mean, +$3,148.33 trimmed mean, +$3,791.50 median, +$847.52 LCB95 and 22/3
signs. Capacity 10 yields +$3,577.62 mean, +$3,756.22 trimmed, +$3,791.50
median, +$2,208.67 LCB95 and the same 22/3 signs.

The paired direct comparison remains inconclusive:
`PM(8)-PM(10) = -$482.34`, median $0, IC95 `[-$2,411.79, +$1,447.11]`,
with 4/14/7 wins/ties/losses. Therefore the pre-registered lower-capacity
tiebreak selects only `EARLY_COW_CAPACITY = 8`.

Run this single candidate on virgin Validation 60000–60049 versus frozen V11,
both seats, 12 workers and no telemetry. It advances only if LCB95, paired
mean, trimmed mean and median are positive, positive seeds exceed negative
seeds, and win rate exceeds 50%. Capacity 10 is closed and may not be tried on
Validation. Holdout 61000–61099 remains unopened.

## Animals V10 — Validation result and pre-registered Holdout

Early Cow capacity 8 passes every pre-registered criterion on virgin
Validation 60000–60049: +$1,901.75 paired mean, +$2,065.40 trimmed mean,
+$3,768.25 median, +$310.98 LCB95, 43/7 signs and 87.00% win rate. The effect
is noisier and smaller than TRAIN25 but remains positive under the primary
confidence-bound rule.

Run this exact single policy once on Holdout 61000–61099 versus frozen V11,
both seats, 12 workers and no telemetry. Promote only if LCB95, paired mean,
trimmed mean and median are positive, positive seeds exceed negative seeds,
and win rate exceeds 50%. Otherwise V11 remains champion and this Animals V10
family closes without parameter rescue.

## Animals V10 — Holdout result and Baseline V12 promotion

The locked early capacity 8 policy passes Holdout 61000–61099 with +$1,951.59
paired mean, +$2,076.57 trimmed mean, +$3,700.00 median, +$839.04 LCB95,
83/17 signs and 87.50% win rate. Promote it as Baseline V12 with Cow entry day
6, early capacity 8 and full capacity 10 from day 8. `baseline_v12.py` and
`submission.py` are byte-identical at SHA-256
`D01A2D2F50B4B8E328C6102BE9E8ABDCB5DC665CC1C92CE175D392A3451AE37D`.
All 35 unit tests pass and the modular-vs-frozen smoke is exact on reused seeds
61000–61002.

## Animals V11 — pre-registered Cow full-capacity-day grid

**HYPOTHESIS.** V12's eight-Cow day-6 stage captures the useful early animal
pipeline, but enabling the last two slots on day 8 may still displace Melon and
create the negative tail seen on 17/100 Holdout seeds.

**MECHANISM.** Moving the eight-to-ten transition changes only the timing of
two marginal pastures/Cows. A later transition preserves crop capacity and
liquidity without surrendering the profitable first eight Cows; an earlier
transition tests whether completing the animal pipeline sooner compounds.

**INTERVENTION.** Keep entry day 6, early capacity 8, maximum 10 and every V12
setting fixed. Vary only `COW_FULL_CAPACITY_DAY` over 7, 8 (exact control), 9,
10, 12 and 15 on virgin TRAIN12 62000–62011 versus frozen V12, both seats, 12
workers and no telemetry.

**FALSIFICATION/SELECTION.** Reject changed days if none has positive mean,
trimmed mean and median with more positive than negative seeds. LCB95 > 0 is a
strong signal. If the best robust candidate is a boundary, expand the grid on
the same TRAIN12 before selection. Otherwise send at most the best candidate
and one close neighbor to TRAIN25 62000–62024. Validation 63000–63049 and
Holdout 64000–64099 remain unopened.

## Animals V11 — initial TRAIN12 result and upper-grid preregistration

Day 8 exactly reproduces V12. Days 7 and 9 are negative; days 10 and 12 alter
only two seeds and fail with zero median and negative LCB95. Day 15 is a sharp
boundary winner at +$4,024.75 paired mean, +$4,038.15 trimmed mean, +$4,403
median, +$3,150.37 LCB95, 12/0 signs and 87.50% win rate.

Because day 15 is the upper edge, do not select it yet. Reuse the same TRAIN12
and run only full-capacity days 16, 18, 20, 22 and 30, retaining days 8 and 15
as verified cached references. If the best point remains the upper boundary,
treat eight Cows indefinitely as a valid hypothesis; otherwise locate an
interior maximum or plateau before TRAIN25. Validation remains closed.

## Animals V11 — upper-grid result and fine-grid preregistration

The upper expansion makes day 15 an interior maximum. Day 16 remains strong
at +$2,068.17 mean and +$1,253.07 LCB95, but day 18 falls to +$1,031, days
22/30 are the same +$1,069 policy, and day 20 is negative. The best observed
point is therefore not the no-tenth-Cow boundary.

Before TRAIN25, execute only the missing days 13, 14 and 17 on the same seeds,
reusing days 15 and 16. Then select at most the best candidate and one close
neighbor. Prefer a central/lower-intervention value if their direct paired
difference is inconclusive. Do not open Validation.

## Animals V11 — fine-grid result and TRAIN25 preregistration

Days 13 and 14 have zero medians; day 17 is weak with negative LCB95. Day 15
remains the unique maximum. Its direct paired advantage over the only strong
neighbor, day 16, is +$1,956.58 mean, +$2,147.25 median, IC95
`[+$1,182.90, +$2,730.27]` and 10/0/2 wins/ties/losses. Select only day 15.

Lock the day-15 TRAIN12 raw at SHA-256
`7D6422A78EFC329A4C992C52AC9FC786BFF588F32A5486A55D13AA0CD0E35EC8`
and execute only seeds 62012–62024. It advances to Validation if full TRAIN25
keeps positive paired mean, trimmed mean and median with more positive than
negative seeds; LCB95 > 0 is strong evidence. No other day may be rescued from
the new seeds.

## Animals V11 — TRAIN25 result and pre-registered Validation

Full-capacity day 15 confirms on 62000–62024 at +$3,822.62 paired mean,
+$3,854.28 trimmed mean, +$4,364 median, +$3,213.13 LCB95 and 25/0 signs.
Run this sole candidate on virgin Validation 63000–63049 versus frozen V12,
both seats, 12 workers and no telemetry. It advances only if LCB95, mean,
trimmed mean and median are positive, positive seeds exceed negative seeds,
and win rate exceeds 50%. No other full-capacity day may use Validation;
Holdout 64000–64099 remains unopened.

## Animals V11 — Validation result and pre-registered Holdout

Full-capacity day 15 passes Validation 63000–63049 at +$3,482.74 paired mean,
+$3,652.23 trimmed mean, +$4,462.75 median, +$2,531.63 LCB95, 46/4 signs and
90.00% win rate. Run this exact policy once on Holdout 64000–64099 versus
frozen V12, both seats, 12 workers and no telemetry. Promote only if all six
criteria remain positive/passing; otherwise V12 remains champion and the
family closes without trying a neighboring day.

## Animals V11 — Holdout result and Baseline V13 promotion

Full-capacity day 15 passes Holdout 64000–64099 at +$3,177.59 paired mean,
+$3,324.01 trimmed mean, +$4,219.50 median, +$2,580.39 LCB95, 93/7 signs and
89.00% win rate. Promote Baseline V13 with early capacity eight from day 6 and
full capacity ten from day 15. `baseline_v13.py` and `submission.py` are
byte-identical at SHA-256
`AE9F5262D341C5EF32FBE1810F801CE74581BDB687976414D108DD3C99C5CF53`.
All 35 tests pass and the modular-vs-frozen smoke is exact on reused seeds
64000–64002.

## Animals V12 — pre-registered V13-aware Cow-capacity grid

**HYPOTHESIS.** V13 changes the marginal economics of Cow slots: the first
eight arrive from day 6 while all additional slots wait until day 15. The old
capacity-10 optimum was measured with all Cows entering together and need not
remain optimal under this staged schedule.

**MECHANISM.** Slots 9+ now consume pasture, wheat and actions only in the late
worker-rich phase. One or more additional Cows may monetize spare late labor,
while too many should recreate land/action crowding. Conversely, capacity
eight tests whether even the promoted final two are unnecessary.

**INTERVENTION.** Keep entry day 6, early cap 8, full-capacity day 15 and every
V13 setting fixed. Vary only `MAX_COWS = 8,9,10,11,12,14` on virgin TRAIN12
65000–65011 versus frozen V13, both seats, 12 workers and no telemetry. Ten
must reproduce V13 exactly.

**FALSIFICATION/SELECTION.** Promising requires positive mean, trimmed mean and
median with positive signs exceeding negatives; LCB95 > 0 is strong. Expand
if capacity 14 wins. Otherwise take at most the best robust capacity and one
close neighbor to TRAIN25 65000–65024. Validation 66000–66049 and Holdout
67000–67099 remain unopened.

## Animals V12 — initial TRAIN12 result and upper-grid preregistration

Capacity 10 exactly reproduces V13. Reducing to 8 or 9 loses on all 12 seeds.
Capacity 11 yields +$1,121.04 mean and +$195.51 LCB95; capacity 12 yields
+$1,213.42 mean and +$276.88 LCB95, both with 10/2 signs. Boundary capacity 14
has the highest mean (+$1,261.96) and median (+$1,951.75) but only 7/5 signs
and -$276.64 LCB95.

Because 14 is the upper boundary by mean, execute capacities 16, 18 and 20 on
the same TRAIN12, reusing controls 10 and 14. Do not select 12 merely for its
current robustness until the upper side is closed. Validation remains unopened.

## Animals V12 — upper-grid result and fine-grid preregistration

The upper side is closed: capacity 16 gives -$964.96 mean with 5/7 signs,
capacity 18 gives -$8,151.54 with 0/12 and capacity 20 gives -$14,670.79 with
0/12. The useful region is therefore 11–14.

Execute only missing capacities 13 and 15 on the same TRAIN12, reusing the
existing grid. Then choose at most two candidates using paired robustness and
direct comparison; do not prefer capacity 14 solely for its current boundary
mean because its LCB is negative and signs are only 7/5. Validation stays closed.

## Animals V12 — fine-grid result and TRAIN25 preregistration

Capacity 13 is the unique fine-grid maximum at +$2,496.54 mean, +$2,740.25
trimmed mean, +$2,926 median, +$1,533.84 LCB95 and 11/1 signs. Capacity 15 is
negative. Thirteen directly beats 12 by +$1,283.13 with IC95
`[+$731.01, +$1,835.24]`; versus 14 its +$1,234.58 difference remains
inconclusive with IC95 `[-$271.44, +$2,740.60]`.

Lock raw capacities 13 and 14 at SHA-256 `C4BEF809...24F0A8` and
`A17C7512...0CD657`, then execute only seeds 65012–65024 for both. If both are
strong and direct CI excludes zero, choose the favored capacity. If only one
is strong, choose it. If both are strong and direct CI remains inconclusive,
choose 13 as the lower-capacity and initially more robust intervention. If
neither is strong, close without Validation.

## Animals V12 — TRAIN25 result and pre-registered Validation

Capacity 13 remains strong on TRAIN25 65000–65024 at +$1,381.52 paired mean,
+$1,558.57 trimmed mean, +$2,615 median, +$287.21 LCB95 and 20/5 signs.
Capacity 14 falls to +$394.92 mean, -$1,065.82 LCB95 and 14/11 signs, so only
13 is selected (`PM(13)-PM(14)` +$986.60, IC95 `[-$29, +$2,002.20]`).

Run capacity 13 alone on Validation 66000–66049 versus frozen V13, both seats,
12 workers and no telemetry. It advances only if LCB95, paired mean, trimmed
mean and median are positive, positive seeds exceed negatives and win rate
exceeds 50%. Holdout 67000–67099 remains unopened.

## Animals V12 — Validation result and pre-registered Holdout

Capacity 13 passes all six Validation criteria on 66000–66049, though the
primary bound is narrow: +$950.15 paired mean, +$1,102.06 trimmed mean,
+$1,914.50 median, +$103.99 LCB95, 35/15 signs and 71.00% win rate.

Run the unchanged capacity 13 policy once on Holdout 67000–67099 versus frozen
V13, both seats, 12 workers and no telemetry. Promote only if all six criteria
pass again. If it fails, V13 remains champion; do not try capacity 12 or 14 on
this Holdout.

## Animals V12 — Holdout failure; no promotion

Capacity 13 does not pass Holdout 67000–67099. Mean (+$378.45), trimmed mean
(+$455.68), median (+$1,281), 65/35 signs and 61.50% win rate are positive,
but the primary LCB95 is -$231.34. Baseline V13 remains champion. Capacities
12 and 14 may not use this Holdout, and the capacity family is closed.

## Workers V7 — pre-registered V13-aware late-floor grid

**HYPOTHESIS.** V13 shifts the last Cow pasture/build/pickup/place wave from
day 8 to day 15, exactly where the promoted late worker floor begins. The old
V11-aware floor optimum may no longer match this redistributed workload.

**MECHANISM.** A sixth or seventh late worker could complete the delayed Cow
wave and subsequent feed/care/harvest pipeline sooner; too many workers should
add idle movement or accelerate low-value work. Floor four tests whether the
new staging actually reduces required labor.

**INTERVENTION.** Keep every V13 setting fixed and vary only
`ANIMAL_PHASE_HIRE_FLOOR = 4,5,6,7,8` from days 15–27 on virgin TRAIN12
68000–68011 versus frozen V13, both seats. Floor 5 must reproduce V13 exactly.
Collect targeted late-worker and animal telemetry only.

**FALSIFICATION/SELECTION.** Reject if no changed floor has positive mean,
trimmed mean and median with positive signs exceeding negatives. LCB95 > 0 is
strong. Expand if 8 wins; otherwise take at most the best robust floor and one
close neighbor to TRAIN25 68000–68024. Validation 69000–69049 and Holdout
70000–70099 remain unopened.

## Workers V7 — TRAIN12 result and TRAIN25 preregistration

Floor 5 exactly reproduces V13. Floor 4 is decisively harmful; floor 6 is
effectively neutral at +$44.33 with 6/6 signs; floor 8 loses -$1,145.04.
Interior floor 7 is the only promising variant at +$297.12 paired mean,
+$290.45 trimmed mean, +$281.25 median, -$545.84 LCB95 and 8/4 signs. Its
targeted diagnostics show near-saturated action use (0.995), so the causal
workload hypothesis remains plausible despite the noisy margin.

Lock floor 7 at SHA-256
`D69CA7962E43CF19195CCEBF30F6B9853092892F75D31E6A0624962A49D88C93` and
execute only seeds 68012–68024 without telemetry. It advances if full TRAIN25
retains positive mean, trimmed mean and median with more positive than negative
seeds; LCB95 > 0 is strong. Do not send floor 6 or 8 to new seeds.

## Workers V7 — TRAIN25 result and pre-registered Validation

Floor 7 remains positive on full TRAIN25 68000–68024: +$467.00 paired mean,
+$478.87 trimmed mean, +$418 median, -$51.47 LCB95 and 18/7 signs. It passes
the pre-registered TRAIN filter but is not yet strong.

Run this single floor on Validation 69000–69049 versus frozen V13, both seats,
12 workers and no telemetry. It advances only if LCB95, paired mean, trimmed
mean and median are positive, positive seeds exceed negatives, and win rate
exceeds 50%. Holdout 70000–70099 remains unopened.

## Workers V7 — Validation result and pre-registered Holdout

Late floor 7 passes Validation 69000–69049 at +$573.75 paired mean, +$601.99
trimmed mean, +$703.25 median, +$207.21 LCB95, 36/14 signs and 74.00% win
rate. Run the unchanged floor once on Holdout 70000–70099 versus frozen V13,
both seats, 12 workers and no telemetry. Promote only if all six standard
criteria pass; otherwise V13 remains champion and no adjacent floor is tried.

## Workers V7 — Holdout result and Baseline V14 promotion

Late floor 7 passes Holdout 70000–70099 at +$623.06 paired mean, +$607.88
trimmed mean, +$793.25 median, +$358.63 LCB95, 80/20 signs and 78.00% win
rate. Promote Baseline V14 with `ANIMAL_PHASE_HIRE_FLOOR = 7` on days 15–27.
`baseline_v14.py` and `submission.py` are byte-identical at SHA-256
`713D41964CE8B718D90DEEBB06E227EE3F563A5DD0DD303BF38B0633C370F4A5`.
All 35 tests pass and modular-vs-frozen is exact on reused seeds 70000–70002.

## Animals V13 — pre-registered V14 worker/Cow interaction

**HYPOTHESIS.** Capacity 13 failed Holdout under V13's late worker floor 5,
but V14 independently proves that floor 7 is better for the day-15 animal
workload. The extra labor may stabilize the three additional late Cow slots.

**MECHANISM.** Additional pasture placement, feed, care and harvest tasks were
previously competing for a nearly saturated late action budget. Two promoted
workers may convert the extra Cow revenue without the same crop/task backlog.

**INTERVENTION.** Against frozen V14, change only `MAX_COWS` from 10 to 13;
keep early capacity 8, full-capacity day 15 and late floor 7. Because this is a
single binary interaction, run direct TRAIN25 71000–71024, both seats, 12
workers and no telemetry.

**FALSIFICATION.** Advance only if paired mean, trimmed mean and median are
positive and positive seeds exceed negatives; LCB95 > 0 is strong. Otherwise
close the interaction without trying capacities 11, 12 or 14. Validation
72000–72049 and Holdout 73000–73099 remain unopened.

## Animals V13 — TRAIN25 result and pre-registered Validation

With V14's promoted late floor 7, capacity 13 now yields +$2,904.86 paired
mean, +$2,984.13 trimmed mean, +$3,905 median, +$1,821.50 LCB95 and 20/5
signs on virgin TRAIN25 71000–71024. The interaction is substantially stronger
than capacity 13 under V13, supporting the labor-bottleneck mechanism.

Run only `MAX_COWS=13` on Validation 72000–72049 versus frozen V14, both seats,
12 workers and no telemetry. Require all six standard criteria before opening
Holdout 73000–73099. No capacity neighbor may enter Validation.

## Animals V13 — Validation result and pre-registered Holdout

The V14 + 13-Cow interaction passes Validation 72000–72049 at +$2,807.65
paired mean, +$2,856.56 trimmed mean, +$3,482.50 median, +$1,971.74 LCB95,
40/10 signs and 72.00% win rate. Run this exact candidate once on Holdout
73000–73099 versus frozen V14, both seats, 12 workers and no telemetry.
Promote only if all six criteria pass; otherwise V14 remains champion.

## Animals V13 — Holdout result and Baseline V15 promotion

The V14 + 13-Cow interaction passes Holdout 73000–73099 at +$1,929.99 paired
mean, +$1,995.58 trimmed mean, +$1,904.25 median, +$1,191.06 LCB95, 67/33
signs and 62.50% win rate. Promote Baseline V15 with `MAX_COWS = 13`, keeping
early capacity 8, full capacity day 15 and late worker floor 7.
`baseline_v15.py` and `submission.py` are byte-identical at SHA-256
`2B7D674C676F23403D14F0F559549F03F49821A1A0B7180741AB2B106C97ABB5`.
All 35 tests pass and modular-vs-frozen is exact on reused seeds 73000–73002.

## Workers V8 — pre-registered V15-aware late-floor grid

**HYPOTHESIS.** V15 raises the mature herd from ten to thirteen Cows. The
promoted late worker floor 7 was selected under the ten-Cow V13 workload, so
the marginal labor optimum may now be higher.

**MECHANISM.** Three extra Cows add pasture placement, feed, care and harvest
tasks throughout days 15–27. An eighth or ninth worker may complete that
pipeline earlier; excessive workers should instead add idle movement or
accelerate lower-value work.

**INTERVENTION.** Keep every V15 setting fixed and vary only
`ANIMAL_PHASE_HIRE_FLOOR = 6,7,8,9,10` from days 15–27 on virgin TRAIN12
74000–74011 versus frozen V15, both seats and 12 benchmark workers. Floor 7
must reproduce V15 exactly. Collect only targeted worker/animal telemetry.

**FALSIFICATION/SELECTION.** Reject if no changed floor has positive mean,
trimmed mean and median with positive signs exceeding negatives. LCB95 > 0 is
strong. If floor 10 wins robustly, expand upward on the same TRAIN12;
otherwise take at most the best robust interior floor and one close neighbor
to TRAIN25 74000–74024. Validation 75000–75049 and Holdout 76000–76099 remain
unopened.

## Workers V8 — TRAIN12 result and rejection

Floor 7 reproduces V15 exactly and remains the unique optimum. Floor 6 loses
-$514.00 mean with 2/10 signs; floor 8 loses -$595.71 with 6/6 signs and a
negative trimmed mean; floors 9 and 10 deteriorate to -$1,465.54 and
-$3,458.50. No changed floor passes the pre-registered TRAIN filter, so close
Workers V8 without opening 74012–74024, Validation or Holdout.

## Animals V14 — pre-registered V15-aware early-capacity grid

**HYPOTHESIS.** V15's early Cow capacity 8 was selected when the mature target
was ten Cows. Raising the mature target to thirteen may shift the best number
of Cows/Pastures admitted during days 6–14.

**MECHANISM.** More early Cows could advance Milk and Fertilizer before the
day-15 expansion, but consume crop tiles and cash; fewer could protect Melon
rotation but delay productive animal capital. The optimum need not scale
linearly with the final herd.

**INTERVENTION.** Keep all V15 settings fixed and vary only
`EARLY_COW_CAPACITY = 6,8,10,12,13` before full capacity day 15 on virgin
TRAIN12 77000–77011 versus frozen V15, both seats, 12 workers and targeted
animal/crop telemetry. Capacity 8 must reproduce V15 exactly.

**FALSIFICATION/SELECTION.** Reject if no changed capacity has positive mean,
trimmed mean and median with positive signs exceeding negatives. LCB95 > 0 is
strong. Use this coarse grid only to locate a region; fill at most the missing
adjacent capacities around a promising maximum on the same TRAIN12, then send
at most two locked candidates to TRAIN25 77000–77024. Validation 78000–78049
and Holdout 79000–79099 remain unopened.

## Animals V14 — coarse TRAIN12 result and neighbor preregistration

Capacity 8 reproduces V15 exactly and is the coarse maximum. Every changed
point is harmful: capacity 6 collapses to -$25,476.25 with 0/12 signs;
capacities 10, 12 and 13 yield -$2,786.67, -$4,543.79 and -$6,997.67.

The only unmeasured immediate neighbors of the control maximum are 7 and 9.
Execute exactly those two on the same TRAIN12, reusing capacity 8. Advance
only if a neighbor passes the original positive mean/trimmed/median and sign
filter; otherwise close Animals V14 without using any additional seeds.

## Animals V14 — neighbor result and rejection

Neither neighbor survives: capacity 7 loses -$17,670.08 with 0/12 signs and
capacity 9 loses -$2,539.50 with 0/12. Capacity 8 is a sharp local optimum;
close the family without opening 77012–77024, Validation or Holdout.

## Animals V15 — pre-registered V15-aware full-capacity-day grid

**HYPOTHESIS.** Full-capacity day 15 was optimized when the staged herd grew
from eight to ten Cows. V15 now adds five Cows at that transition, so the best
timing may move even though early capacity 8 remains optimal.

**MECHANISM.** Opening thirteen-Cow capacity earlier compounds more Milk but
creates a larger simultaneous pasture/cash/task shock; delaying can protect
crop rotation and let the seven-worker pipeline absorb the expansion.

**INTERVENTION.** Keep all V15 settings fixed and vary only
`COW_FULL_CAPACITY_DAY = 12,15,18,21,24` on virgin TRAIN12 80000–80011 versus
frozen V15, both seats, 12 workers and no telemetry. Day 15 must reproduce V15
exactly.

**FALSIFICATION/SELECTION.** Reject if no changed day has positive mean,
trimmed mean and median with positive signs exceeding negatives. LCB95 > 0 is
strong. Use the coarse grid to locate a region, then test only missing
immediate neighbors around a promising maximum on the same TRAIN12. Advance
at most two locked candidates to TRAIN25 80000–80024. Validation 81000–81049
and Holdout 82000–82099 remain unopened.

## Animals V15 — coarse TRAIN12 result and neighbor preregistration

Day 15 reproduces V15 exactly and remains the coarse maximum. Day 12 loses
-$3,493.00; days 18, 21 and 24 lose -$7,383.79, -$9,959.83 and -$9,959.83,
all with negative robust statistics and predominantly negative seeds.

Execute only missing immediate neighbors days 14 and 16 on the same TRAIN12,
reusing day 15. Advance only if a neighbor passes the original robust TRAIN
filter; otherwise close Animals V15 without opening any additional seeds.

## Animals V15 — neighbor result and rejection

Days 14 and 16 both fail at -$3,557.79 and -$3,601.46 mean, with negative
trimmed means/medians and 3/9 signs. Full-capacity day 15 is a sharp optimum;
close the family without opening 80012–80024, Validation or Holdout.

## Animals V16 — pre-registered feed-Wheat buffer grid

**HYPOTHESIS.** V15 spends about $27.7k per game buying Wheat while targeting
two units per live animal. Large replenishment batches may inflate the dynamic
price and immobilize cash; a smaller buffer may preserve feeding while buying
more gradually.

**MECHANISM.** Change only the target stock used by `BUY_PRODUCT WHEAT`.
Lower values reduce batch size and market impact but risk missed feeds; higher
values insure logistics at greater capital and price cost.

**INTERVENTION.** Add `ANIMAL_FEED_WHEAT_BUFFER = 2` and vary only this value
over `0,1,2,3,4` on virgin TRAIN12 83000–83011 versus frozen V15, both seats,
12 workers and targeted animal telemetry. Buffer 2 must reproduce V15 exactly.
The existing sale reserve, feed priority, Cow policy and every other setting
remain unchanged.

**FALSIFICATION/SELECTION.** Reject if no changed buffer has positive mean,
trimmed mean and median with positive signs exceeding negatives. LCB95 > 0 is
strong. If boundary 0 or 4 wins robustly, extend only that direction on the
same TRAIN12 when feasible; otherwise advance at most the best robust value
and one close neighbor to TRAIN25 83000–83024. Validation 84000–84049 and
Holdout 85000–85099 remain unopened.

## Animals V16 — TRAIN12 result and rejection

Buffer 2 reproduces V15 exactly. Buffer 1 cuts mean Wheat spend from about
$27.2k to $15.7k but also reduces feeding and Milk; its +$263.75 mean is not
robust (trimmed -$501, median -$702.50, 6/6 signs, LCB95 -$3,415). Buffer 0
collapses, while 3 and 4 lose -$4.5k and -$4.8k. No candidate passes the
pre-registered filter, so close Animals V16 without opening further seeds.

## Animals V17 — pre-registered Wheat-pickup-priority grid

**HYPOTHESIS.** V15's late workers are about 99% utilized. When any animal is
unfed, Wheat pickup has effective priority 800, below FEED and WATER even
though FEED cannot run without Wheat in a worker inventory. Raising pickup
priority may prevent avoidable missed feeds and Cow churn.

**MECHANISM.** Earlier shed pickup places existing Wheat into worker hands
before the saturated assignment consumes all workers. Too high a priority may
displace critical watering or productive harvest tasks.

**INTERVENTION.** Keep every V15 setting fixed and vary only base
`P_PICKUP_WHEAT = 400,600,800,1000,1200` on virgin TRAIN12 86000–86011 versus
frozen V15, both seats, 12 workers and targeted animal telemetry. The existing
+200 unfed bonus remains. Priority 600 must reproduce V15 exactly.

**FALSIFICATION/SELECTION.** Reject if no changed priority has positive mean,
trimmed mean and median with positive signs exceeding negatives. LCB95 > 0 is
strong. If 1200 wins robustly, expand upward on the same TRAIN12; otherwise
advance at most the best robust priority and one close neighbor to TRAIN25
86000–86024. Validation 87000–87049 and Holdout 88000–88099 remain unopened.

## Animals V17 — TRAIN12 result and rejection

Priority 600 reproduces V15 exactly and is the only viable point. Lowering to
400 loses -$31,795.17 and raising to 800, 1000 or 1200 loses -$18,759.71,
-$27,808.50 and -$35,227.67; every changed priority has 0/12 signs. The high
values displace other work, reduce feeding and increase Cow replacement.
Close Animals V17 without opening further seeds.

## Animals V18 — pre-registered CARE-priority grid

**HYPOTHESIS.** CARE produces a future extra unit only when the Cow is also
fed, while V15's late workforce is saturated. Its current priority 700 may
over- or under-value that deferred Milk relative to harvest, pickup and water.

**MECHANISM.** Lower CARE priority frees actions for immediately executable
work but loses accumulated production bonuses; higher priority compounds Milk
but can displace feeding/watering and create downstream churn.

**INTERVENTION.** Keep every V15 setting fixed and vary only
`P_CARE = 500,600,700,800,900` on virgin TRAIN12 89000–89011 versus frozen
V15, both seats, 12 workers and targeted animal telemetry. Priority 700 must
reproduce V15 exactly.

**FALSIFICATION/SELECTION.** Reject if no changed priority has positive mean,
trimmed mean and median with positive signs exceeding negatives. LCB95 > 0 is
strong. If a boundary wins robustly, extend only that direction on the same
TRAIN12; otherwise advance at most the best robust value and one close
neighbor to TRAIN25 89000–89024. Validation 90000–90049 and Holdout
91000–91099 remain unopened.

## Animals V18 — TRAIN12 result and TRAIN25 preregistration

CARE 600 is the only changed value passing the pre-registered TRAIN filter at
+$1,335.33 paired mean, +$187.75 trimmed mean, +$363.50 median, -$2,037.84
LCB95 and 7/5 signs. CARE 500 has negative trimmed mean/median, while 800 and
900 are harmful. Lock CARE 600 raw CSV at SHA-256
`30A3476E9F82E9117F9B85C89C06EDAE820C7BE955CB25A9786FFBD6FFF9AAF1`.

Execute only CARE 600 on remaining TRAIN seeds 89012–89024, both seats, versus
frozen V15 with 12 workers and no telemetry. It advances only if full TRAIN25
retains positive paired mean, trimmed mean and median with positive signs
exceeding negatives. Validation and Holdout remain unopened.

## Animals V18 — TRAIN25 result and Validation preregistration

CARE 600 passes full TRAIN25 89000–89024 at +$1,595.22 paired mean, +$1,118.87
trimmed mean, +$390.50 median, -$317.76 LCB95 and 17/8 signs. Run only this
locked candidate on Validation 90000–90049 versus frozen V15, both seats,
12 workers and no telemetry. It advances only if LCB95, paired mean, trimmed
mean and median are positive, positive seeds exceed negatives and game win
rate exceeds 50%. Holdout 91000–91099 remains unopened.

## Animals V18 — Validation failure; no Holdout

CARE 600 remains positive on Validation 90000–90049 at +$1,028.61 paired
mean, +$1,046.20 trimmed mean, +$391 median, 31/19 signs and 65% win rate, but
fails the primary gate with LCB95 -$721.30. Do not open Holdout 91000–91099;
Baseline V15 remains champion and the CARE-priority family is closed.

## Opening V1 — pre-registered V15 radiography

Before changing policy, replay frozen V15 against itself only on already-open
diagnostic seeds 89000–89011. Extract both player seats turn by turn for days
0–5, including all 24 turns of day 0. Measure cash before/after MARKET, daily
cash area, spend categories, worker/action use, task-pressure proxy, crop/seed
pipeline, market order legality and hypothetical seed demand at workers×6.

Define `IDLE_CASH_AREA` as the sum of post-MARKET cash across turns. Estimate
`PRODUCTIVE_CAPITAL_DEPLOYED` as cumulative seed, hire, animal, feed-product and
land outlays; cap its initial-capital component at $3,000 for deployment-time
thresholds. This is diagnostic only and cannot select or promote a policy.
Opening TRAIN 92000–92024, Validation 93000–93049 and Holdout 94000–94099
remain unopened.

## Workers V10 — TRAIN12 result and TRAIN25 preregistration

Floor 8 is the sole robust changed point on TRAIN12 176000–176011: +$1,473.29
paired mean, +$1,367.95 trimmed mean, +$725.75 median, +$512.84 LCB95 and
10/2 signs. Floor 7 is the exact V28 control. Floor 9 has +$530.33 mean but
fails with -$196.50 median and 4/8 signs; floor 10 loses -$995.75 and floor 6
loses -$3,964.29 with 0/12 signs. The interior maximum needs no boundary grid.

Lock floor 8's TRAIN12 CSV at SHA-256
`C3866E7DEE61261DA28AC30A8C944D669F96CD15290780F9677B49DEBB20EE5C`.
Advance only floor 8 to full TRAIN25, reusing 176000–176011 and executing only
176012–176024. It passes only with positive paired mean, trimmed mean and
median and more positive than negative seeds; LCB95 > 0 is strong. Validation
177000–177049 and Holdout 178000–178099 remain unopened.

## Opening V1 — radiography result and forced-Wheat preregistration

The replay covers 24 player-games and reproduces MARKET cash exactly. V15
holds mean end-of-day cash of $2,890, $2,799, $2,716.58 and $2,680.17 on days
0–3 while cumulative productive-capital outlay reaches only $319.83. Mean
`IDLE_CASH_AREA` through day 5 is $332,393.50 turn-dollars ($13,849.73
dollar-days). The first Melon is not planted until mean turn 108.38 (day 4).

Order capacity and legality do not explain the delay: no turn exceeds six
MARKET orders against the limit of ten, and hiring is legal on every observed
turn. The seed target is exactly `workers * 3`, while both purchase and crop
assignment force Wheat on days 0–2. On day 3 assignment has already switched
to economic scoring but MARKET still forces Wheat, creating a one-day
composition mismatch. Actions are also scarce (nearly all available actions
are used on days 0–3 and the task-pressure proxy remains positive), but the
cash cannot buy the intended crop while MARKET continues to force Wheat.

**CAUSAL DIAGNOSIS.** The primary constraints are seed-target/composition
(B/C/D) plus execution capacity (E); there is no evidence for MARKET order
capacity (A), cash affordability (G) or terrain (H). The first isolated axis
changes composition only: add `FORCED_WHEAT_PURCHASE_LAST_DAY = 3`, affecting
only MARKET seed selection and leaving the existing assignment cutoff,
workers, `workers * 3`, priorities, land, animals and economy untouched.

**TRAIN12 INTERVENTION.** Test last day `-1,0,1,2,3` on virgin seeds
92000–92011 versus frozen V15, both seats and 12 workers. Value 3 must reproduce
V15 exactly; -1 means never force Wheat purchases. A changed value advances
only with positive paired mean, trimmed mean and median and more positive than
negative seeds; LCB95 > 0 is strong. If the best robust value is adjacent to a
close neighbor, advance at most those two to TRAIN25. Validation 93000–93049
and Holdout 94000–94099 remain unopened.

## Opening V1 — TRAIN12 result and TRAIN25 preregistration

Removing forced Wheat purchases is the natural boundary winner. Last day -1
scores +$14,492.83 paired mean, +$16,192.75 trimmed mean, +$17,303.50 median,
+$8,035.81 LCB95 and 11/1 signs. Days 0, 1 and 2 score +$10,365.25,
+$4,970.29 and +$4,904.38 respectively; day 3 is the exact V15 control.

The direct TRAIN12 difference `PM(-1)-PM(0)` is +$4,127.58 with median
+$5,255, 10/2 signs and CI95 [-$2,538.89, +$10,794.06], so it does not yet
exclude the close neighbor. Lock the raw -1 and 0 CSVs at SHA-256
`FE00B2E5D981E888566870BC19B4561A3BEBAD56CCD1234E23B0119BF365B39B` and
`365B1AAE7147C19320929AAAE5D756DD9E41B731838AD9BE18F597C812AD2916`.
Execute only these two values on remaining TRAIN 92012–92024 and combine with
the locked first 12 seeds. If both remain robust and direct CI95 excludes zero,
select the favored candidate. If inconclusive, select -1 only when its mean,
trimmed mean, median and LCB95 are all at least as strong; otherwise prefer day
0 as the smaller composition change. Do not open Validation or Holdout.

## Opening V1 — TRAIN25 result and Validation preregistration

No forced Wheat decisively wins full TRAIN25: +$15,639.44 paired mean,
+$16,478.24 trimmed mean, +$18,646 median, +$12,180.76 LCB95 and 24/1 signs.
Day 0 remains strong at +$8,714.08, but the direct difference
`PM(-1)-PM(0)` is +$6,925.36, median +$9,622, CI95
[+$3,318.38, +$10,532.34] and 22/3 signs. Select only -1.

Run this locked candidate once on Validation 93000–93049 versus frozen V15,
both seats, 12 workers and no telemetry. It advances only if LCB95, paired
mean, trimmed mean and median are positive, positive seeds exceed negatives
and game win rate exceeds 50%. Holdout 94000–94099 remains unopened.

## Opening V1 — Validation result and Holdout preregistration

The locked no-forced-Wheat candidate passes Validation 93000–93049 at
+$17,906.54 paired mean, +$18,159.23 trimmed mean, +$18,757.75 median,
+$16,091.66 LCB95, 49/1 signs and 98% game win rate. Run this candidate once
on Holdout 94000–94099 versus frozen V15, both seats, 12 workers and no
telemetry. Promote only if LCB95, paired mean, trimmed mean and median are
positive, positive seeds exceed negatives and game win rate exceeds 50%.
Do not test any other Opening policy on this block.

## Opening V1 — Holdout result and Baseline V16 promotion

No forced Wheat passes virgin Holdout 94000–94099 at +$16,048.17 paired mean,
+$16,206.30 trimmed mean, +$15,806 median, +$14,871.99 LCB95, 98/2 signs
and 97.50% game win rate. Promote `FORCED_WHEAT_PURCHASE_LAST_DAY = -1` while
keeping every other V15 setting unchanged. `baselines/baseline_v16.py` and
`submission.py` are byte-identical at SHA-256
`9A8D247A9588940C2DC791B411DDD9FBCD6CBD3E580E5A88FD341223CFEAB6A2`.
Frozen V15 remains preserved at its prior hash.

## Opening V2 — pre-registered modern early-worker grid

**HYPOTHESIS.** The rejected historical Worker V1 accelerated forced Wheat.
V16 instead buys the ROI-selected crop from turn zero, so additional workers
on days 0–3 may now turn initial cash into Melon earlier and compound revenue.

**INTERVENTION.** Vary only existing `EARLY_HIRE_FLOOR = 1,2,3,4,5,6,7,8`
on virgin TRAIN12 95000–95011 versus frozen V16, both seats and 12 processes.
Because V16's Melon floor 7 already dominates on days 4–5, this intervention
changes only the opening worker capacity. Keep crop allocation, seed target
`workers * 3`, market order cap, land, animals, priorities and economy fixed.
Floor 1 must reproduce V16 exactly.

Collect only lightweight day-0–5 worker diagnostics: cash, hires, seed spend,
productive tiles, crop plantings and MOVE/DIG/PLANT/WATER. Reject a changed
floor unless paired mean, trimmed mean and median are positive and positive
seeds exceed negatives; LCB95 > 0 is strong. If floor 8 wins robustly, extend
upward on the same TRAIN12 before selection. Advance at most the best robust
candidate and one close neighbor to TRAIN25 95000–95024. Validation
96000–96049 and Holdout 97000–97099 remain unopened.

## Opening V2 — TRAIN12 result and TRAIN25 preregistration

Floor 2 is the only changed value passing the TRAIN filter: +$1,156 paired
mean, +$289.65 trimmed mean, +$464 median, -$1,241.48 LCB95 and 9/3 signs.
It raises mean productive tiles from 13 to 21 on day 1 and reaches 25 by day 5,
while floor 1 also reaches 25 by day 5. Floors 3–8 are rejected at -$6.5k to
-$52.9k despite often filling the farm earlier; speed alone is not value.

Lock floor 2 TRAIN12 at SHA-256
`6A16332FBF4F66915CE99C111E4260DAFC5C270EA74E7E8ECBB94ECBBACE2331`.
Execute only floor 2 on remaining TRAIN 95012–95024 versus frozen V16, both
seats, 12 workers and no telemetry. It advances only if full TRAIN25 retains
positive paired mean, trimmed mean and median with positive signs exceeding
negatives. Validation and Holdout remain unopened.

## Opening V2 — TRAIN25 result and Validation preregistration

Early-hire floor 2 passes full TRAIN25 95000–95024 at +$1,007.06 paired mean,
+$666.33 trimmed mean, +$1,215 median, -$223.20 LCB95 and 18/7 signs. Run only
this locked candidate on Validation 96000–96049 versus frozen V16, both seats,
12 workers and no telemetry. It advances only if LCB95, paired mean, trimmed
mean and median are positive, positive seeds exceed negatives and game win
rate exceeds 50%. Holdout 97000–97099 remains unopened.

## Opening V2 — Validation failure; no Holdout

Early-hire floor 2 fails Validation 96000–96049 at -$1,059.53 paired mean,
-$546.42 trimmed mean, +$343.50 median, -$2,617.91 LCB95, 30/20 signs and
65% game win rate. The negative mean, trimmed mean and LCB95 fail three gates.
Do not open Holdout 97000–97099; Baseline V16 remains champion and the early
worker-floor family is closed.

## Opening V3 — pre-registered opening seed-target grid

**HYPOTHESIS.** V16 still links seed inventory to `workers * 3`. With Melon
now selected from turn zero, a larger opening inventory may let the upcoming
day-1–3 workforce plant continuously and deploy initial capital earlier. The
counter-hypothesis is that MARKET can replenish just in time, so extra seeds
only immobilize cash without increasing executable plantings.

**INTERVENTION.** Add `OPENING_SEED_TARGET_PER_WORKER = 3`, used only on days
0–3; from day 4 onward retain the fixed target 3. Test `1,2,3,4,6,8,12,16,24`
on virgin TRAIN12 98000–98011 versus frozen V16, both seats and 12 processes.
Keep worker floors, crop scoring, no forced Wheat, order cap, land, animals and
priorities fixed. Target 3 must reproduce V16 exactly.

Collect lightweight day-0–5 cash, seed spend, productive tiles, crop planting
and action diagnostics. Target 24 is the explicit aggressive candidate: it may
drive day-0/1 cash near zero only by purchasing the same ROI-selected Melon
seeds, but it is rejected if they cannot be executed profitably. A changed
target advances only with positive paired mean, trimmed mean and median and
more positive than negative seeds; LCB95 > 0 is strong. Extend upward only if
24 wins robustly and remains executable. Advance at most the best robust value
and one close neighbor to TRAIN25 98000–98024. Validation 99000–99049 and
Holdout 100000–100099 remain unopened.

## Opening V3 — TRAIN12 result and rejection

No changed seed target passes the robust TRAIN filter. Targets 1, 2, 4 and 12
change only one of twelve seeds and have zero trimmed mean and median; target 6
is slightly negative. Targets 8, 16 and 24 collapse at -$30,681.29 with 0/12
signs. The explicit target-24 candidate reduces mean end-of-day cash to $440
on day 0 and $119 on day 1, but productive tiles remain exactly 8 and 13—the
same as V16—and final margin falls catastrophically.

The experiment falsifies cash deployment by pre-purchasing seeds: extra stock
does not create executable PLANT/WATER actions. It also reveals a sharp reserve
threshold: targets 8/16/24 spend about $2,880 by day 3 and retain ~$115, while
target 12 spends $2,800 and retains ~$195 yet usually reproduces V16. Diagnose
this bifurcation only on already-open 98000 data before choosing another axis.
Close Opening V3 without TRAIN25, Validation or Holdout; V16 remains champion.

## Opening V3 — reserve-threshold diagnosis

The target-8/target-12 discontinuity is an operational liquidity threshold,
not productive value from seed inventory. On already-open seed 98000 both
policies have identical productive tiles through day 6, but target 8 finishes
that day with $55 versus $135 for target 12. The hire rule requires the next
Fibonacci wage plus a $50 reserve. Target 8 therefore falls from 23 cumulative
hires on day 6 to only 26 on day 7, while target 12 reaches 29; by day 11 the
gap is 27 versus 44. Target 8 cannot bridge to its first sale, has zero Cows
and zero sales through day 14, and enters the compounding failure observed in
the benchmark. Baseline V16 does not operate near this artificial overbuying
threshold, so do not tune a cash reserve to rescue a rejected seed target.

## Scheduler V1 — pre-registered distance-penalty grid

**HYPOTHESIS.** V16's active scheduler is the greedy assignment in
`Planner._assign`, where each task is scored as `priority - 10 * distance`
plus the existing on-target bonus. The fixed coefficient may either create
avoidable MOVE overhead when too small or delay strategically urgent tasks
when too large. This is a structural routing axis independent of the closed
Opening inventory family.

**INTERVENTION.** Add `TASK_DISTANCE_PENALTY = 10` and vary only
`0, 5, 10, 15, 20, 30, 40` on virgin TRAIN12 101000–101011 versus frozen
V16, both seats and 12 processes. Value 10 must reproduce V16 exactly. Keep
all task priorities, the on-target bonus, crop choice, workers, land, animals
and economy fixed. Collect only cheap final MOVE/action diagnostics; do not
enable full telemetry.

A changed value advances only with positive paired mean, trimmed mean and
median and more positive than negative seeds; LCB95 > 0 is strong. If 0 or 40
wins robustly, extend in that direction on the same TRAIN12 before selecting.
Advance at most the best robust candidate and one close neighbor to TRAIN25
101000–101024. Validation 102000–102049 and Holdout 103000–103099 remain
unopened.

## Scheduler V1 — TRAIN12 result and TRAIN25 preregistration

Penalty 15 is the only strongly robust interior winner: +$3,239.92 paired
mean, +$3,305.10 trimmed mean, +$3,711.75 median, +$2,086.97 LCB95 and 12/0
signs, with worst seed still +$104. Its mean MOVE count is essentially
unchanged (2,290.9 versus 2,290.4), so the gain comes from better task ordering
rather than fewer moves. Penalty 40 also passes the loose TRAIN filter but has
a negative LCB due to one large failure; 20 and 30 have negative means or
LCBs, and 0 is catastrophic. Control 10 reproduces V16 exactly.

Lock penalty 15 TRAIN12 at SHA-256
`0641490D3D9B743E9A003F78C3BBB3EFA1CD355D4D6C7679441E40CEF89505FF`.
It is the sole candidate for full TRAIN25: execute only missing seeds
101012–101024 and combine them with the locked slice. Advance to Validation
only if paired mean, trimmed mean and median remain positive and positive
seeds exceed negatives. Do not open 102000 or 103000 yet.

## Scheduler V1 — TRAIN25 result and Validation preregistration

Penalty 15 confirms on full TRAIN25 101000–101024 at +$3,009.34 paired mean,
+$2,992.22 trimmed mean, +$3,443 median, +$2,189.11 LCB95 and 24/1 signs.
Run this sole locked candidate once on Validation 102000–102049 versus frozen
V16, both seats, 12 workers and no telemetry. It advances only if LCB95,
paired mean, trimmed mean and median are positive, positive seeds exceed
negatives and game win rate exceeds 50%. Holdout 103000–103099 remains
unopened.

## Scheduler V1 — Validation result and Holdout preregistration

Locked penalty 15 passes Validation 102000–102049 at +$3,478.03 paired mean,
+$3,488.92 trimmed mean, +$3,952 median, +$2,900.56 LCB95, 49/1 signs and
93% game win rate. Run it once on Holdout 103000–103099 versus frozen V16,
both seats, 12 workers and no telemetry. Promote only if LCB95, paired mean,
trimmed mean and median are positive, positive seeds exceed negatives and
game win rate exceeds 50%. Do not test another distance coefficient on this
block.

## Scheduler V1 — Holdout result and Baseline V17 promotion

Penalty 15 passes virgin Holdout 103000–103099 at +$3,817.68 paired mean,
+$3,901.10 trimmed mean, +$4,100 median, +$3,368.86 LCB95, 95/5 signs and
90% game win rate. Promote `TASK_DISTANCE_PENALTY = 15` while keeping every
other V16 setting unchanged. Frozen `baselines/baseline_v17.py` and
`submission.py` are byte-identical at SHA-256
`4A36E80CF1645A2EF5EE1FAFE27D386A33EA7593B9756F1A3105EF18E6667A39`.
Baseline V16 remains preserved at its prior hash.

## Scheduler V17 radiography and Scheduler V2 preregistration

Full telemetry on already-open Holdout seeds 103009 and 103011 shows that the
V17 gain is not a uniform reduction in MOVE. On the strong seed, V17 and V16
use exactly 3,358 productive actions and V17 issues seven to eleven extra
MOVEs, but harvests three more times and finishes about $7k ahead. The single
large paired failure is a liquidity bifurcation: as P0 on seed 103011 V17 has
two fewer Melons and one extra cumulative hire by day 4, reaches only $53 on
day 6, then fails the wage-plus-$50 gate and loses the worker/revenue pipeline.
The opposite seat remains strongly favorable. This rare threshold is already
represented in the 95/5 Holdout signs and does not justify post-hoc rescue.

**NEXT HYPOTHESIS.** With distance penalty now fixed at 15, the separate
on-target bonus of 150 controls whether a worker executes a lower-priority
local task or moves toward a higher-priority remote task. It may be redundant,
too sticky or too weak under the new distance scale.

Add `TASK_ON_TARGET_BONUS = 150` without changing behavior and test only
`0, 50, 100, 150, 200, 300, 500` on virgin TRAIN12 104000–104011 versus
frozen V17, both seats and 12 workers. Control 150 must reproduce V17 exactly.
Keep distance penalty 15 and every economic, worker, land, animal and task
priority setting fixed. Collect only cheap MOVE diagnostics. A changed value
advances only with positive paired mean, trimmed mean and median and more
positive than negative seeds; LCB95 > 0 is strong. Extend only if a boundary
wins robustly. Validation 105000–105049 and Holdout 106000–106099 stay closed.

## Scheduler V2 — TRAIN12 rejection

No changed on-target bonus passes the TRAIN filter. Bonus 200 has +$1,284.17
mean but only 5/7 signs, -$511.75 median and negative LCB; bonus 300 has the
same outlier-dependent shape. Bonuses 0, 50, 100 and 500 are negative, while
control 150 reproduces V17 exactly. Reducing MOVE alone is not sufficient:
the more local 500 policy saves about 147 MOVEs per game yet loses $7,870.
Close Scheduler V2 without TRAIN25, Validation or Holdout.

## Scheduler V3 — pre-registered global-matching ablation

**HYPOTHESIS.** The current greedy loop gives the farmer first choice of the
highest-scoring task, then assigns hands sequentially. A distant early worker
can therefore reserve a task that a later worker could execute immediately.
Select the highest-scoring valid pair across all remaining workers and tasks
at each step, while retaining the exact V17 score, inventory constraints and
one-task-per-worker rule.

Add `GLOBAL_GREEDY_ASSIGNMENT = False`. Compare only False (exact V17 control)
and True on virgin TRAIN12 107000–107011 versus frozen V17, both seats and 12
workers. Keep all scores, priorities, market logic and economy fixed; collect
only cheap MOVE diagnostics. True advances to remaining TRAIN25 107012–107024
only if paired mean, trimmed mean and median are positive and positive seeds
exceed negatives; LCB95 > 0 is strong. Validation 108000–108049 and Holdout
109000–109099 remain closed.

## Scheduler V3 — TRAIN12 result and TRAIN25 preregistration

Global worker-task matching wins all 12 TRAIN seeds at +$13,464.58 paired
mean, +$12,126.05 trimmed mean, +$11,435.50 median and +$10,337.43 LCB95.
It reduces mean MOVE actions by 332.1 per game (2,264.2 to 1,932.1), directly
supporting the hypothesized reservation/routing defect. The exact disabled
control reproduces V17 seed by seed.

Lock the TRAIN12 candidate CSV at SHA-256
`5DE65CDABD1376ADFA08E3E6A5CB9995BAE1D07FF4D32FF4E399E407BD5E2DAC`.
Execute only missing TRAIN seeds 107012–107024 with global matching enabled
and combine with the locked slice. It advances only if paired mean, trimmed
mean and median remain positive and positive seeds exceed negatives. Do not
open Validation or Holdout yet.

## Scheduler V3 — TRAIN25 result and Validation preregistration

Global matching confirms on full TRAIN25 at +$10,364.04 paired mean,
+$10,678.17 trimmed mean, +$10,923 median, +$7,009.81 LCB95 and 23/2 signs.
Run this sole locked candidate once on Validation 108000–108049 versus frozen
V17, both seats, 12 workers and no telemetry. It advances only if LCB95,
paired mean, trimmed mean and median are positive, positive seeds exceed
negatives and game win rate exceeds 50%. Holdout 109000–109099 remains closed.

## Scheduler V3 — Validation result and Holdout preregistration

Global matching passes Validation 108000–108049 at +$11,274.12 paired mean,
+$11,258.89 trimmed mean, +$10,949 median, +$10,768.16 LCB95, 50/0 signs
and 99% game win rate. Run the unchanged candidate once on Holdout
109000–109099 versus frozen V17, both seats, 12 workers and no telemetry.
Promote only if LCB95, paired mean, trimmed mean and median are positive,
positive seeds exceed negatives and game win rate exceeds 50%.

## Scheduler V3 — Holdout result and Baseline V18 promotion

Global matching passes virgin Holdout 109000–109099 at +$10,807.65 paired
mean, +$10,938.59 trimmed mean, +$11,037.50 median, +$9,132.42 LCB95, 92/8
signs and 96% game win rate. Promote `GLOBAL_GREEDY_ASSIGNMENT = True` while
keeping every other V17 setting unchanged. Frozen `baselines/baseline_v18.py`
and `submission.py` are byte-identical at SHA-256
`4DFEC7136CA84D2BC200B21D8959D1656A5683ACA071BC1514D4D725B36737BC`.
Baseline V17 remains preserved at its prior hash.

## Scheduler V4 — V18-aware distance recalibration preregistration

**HYPOTHESIS.** Distance penalty 15 was selected under sequential worker
ordering. Global matching changes every worker-task comparison and cuts about
332 MOVEs per game, so the old coefficient is no longer assumed optimal.

Keep global matching enabled and vary only `TASK_DISTANCE_PENALTY =
5,10,15,20,25,30,40` on virgin TRAIN12 110000–110011 versus frozen V18,
both seats and 12 workers. Penalty 15 must reproduce V18 exactly. Keep the
on-target bonus, priorities, market, economy, workers, land and animals fixed;
collect only cheap MOVE diagnostics. A changed value advances only with
positive paired mean, trimmed mean and median and more positive than negative
seeds; LCB95 > 0 is strong. Extend only if a boundary wins robustly.
Validation 111000–111049 and Holdout 112000–112099 remain closed.

## Scheduler V4 — TRAIN12 result and TRAIN25 preregistration

Penalty 30 is the sole selected candidate: +$4,171.88 paired mean,
+$2,792.75 trimmed mean, +$1,337.50 median, -$56.98 LCB95 and 11/1 signs.
Penalty 20 is much weaker; 25 and 40 fail median/sign requirements; lower
values are negative. Control 15 reproduces V18 exactly. Lock penalty 30 at
SHA-256 `348651F2B4E5FDCDF4B5CE8B389C6B85A77595727367D6ACB759C51241983F6A`.
Execute only missing TRAIN seeds 110012–110024 and combine with the locked
slice. Advance only if paired mean, trimmed mean and median remain positive
and positive seeds exceed negatives. Do not open Validation or Holdout yet.

## Scheduler V8 — upper-grid result and fine-grid preregistration

The upper grid turns down after an interior maximum: penalty 50 remains best
at +$2,632.17 mean, +$2,320.95 trimmed, +$2,021 median, +$1,760.70 LCB95 and
12/0 signs; 70 is positive but weaker, 60/80 are marginal, and 100 collapses
to -$6,654.50 with 0/12 signs. Because 40→50 crosses a sharp threshold, run a
final fine grid `45,48,50,52,55` on the same TRAIN12, reusing 50. Select the
most robust interior value/plateau for TRAIN25; do not open Validation or
Holdout.

## Scheduler V8 — fine-grid result and TRAIN25 preregistration

Penalty 50 is the isolated robust optimum on TRAIN12. Penalties 45/48 produce
the same negative policy (-$430 mean, 5/7 signs); 52/55 produce the same weaker
positive policy (+$780 mean, 9/3 signs), while 50 retains +$2,632 mean,
+$2,321 trimmed, +$2,021 median, +$1,761 LCB95 and 12/0 signs. Lock its CSV at
SHA-256 `FF145A475C09B8F0409A27CFFAC1052F4D4BD10E586F910E37290D3260758DBE`.
Execute only missing TRAIN seeds 128012–128024 and combine with the locked
slice. Advance only if paired mean, trimmed mean and median remain positive and
positive seeds exceed negatives. Do not open Validation or Holdout yet.

## Scheduler V8 — TRAIN25 result and Validation preregistration

Penalty 50 confirms on full TRAIN25 at +$2,466.32 paired mean, +$2,339.93
trimmed mean, +$2,022 median, +$1,923.87 LCB95 and 25/0 signs. Lock the
combined TRAIN CSV at SHA-256
`8DF744689F1DAB997AB4DB1827C683CC53803A4C6383EF82EE28FA59CDAADE0D`.
Run this sole candidate once on virgin Validation 129000–129049 versus frozen
V20, both seats, 12 workers and no telemetry. Advance only if LCB95, paired
mean, trimmed mean and median are positive, positive seeds exceed negatives
and game win rate exceeds 50%. Holdout 130000–130099 remains closed.

## Scheduler V8 — Validation result and Holdout preregistration

Penalty 50 passes virgin Validation 129000–129049 at +$2,863.14 paired mean,
+$2,564.77 trimmed mean, +$2,204.25 median, +$1,982.92 LCB95, 48/2 signs
and 95% game win rate. Run the unchanged sole candidate once on Holdout
130000–130099 versus frozen V20, both seats, 12 workers and no telemetry.
Promote only if LCB95, paired mean, trimmed mean and median are positive,
positive seeds exceed negatives and game win rate exceeds 50%. Distance may
not be adjusted from this Holdout.

## Scheduler V8 — Holdout result and Baseline V21 promotion

Penalty 50 passes virgin Holdout 130000–130099 at +$2,729.74 paired mean,
+$2,544.49 trimmed mean, +$1,963 median, +$2,005.46 LCB95, 100/0 signs and
94.5% game win rate. Promote `TASK_DISTANCE_PENALTY=50` while keeping every
other V20 setting unchanged. Frozen `baselines/baseline_v21.py` and
`submission.py` are byte-identical at SHA-256
`36E52314FFBA2E2F297886C9948E839BB22B2948BC43852D63D9CA3419AE7707`.
Baseline V20 remains preserved. Compilation, all 39 tests and a two-seed
modular-vs-V21 smoke on already-open 130000–130001 pass with zero paired
margin.

## Scheduler V9 — V21-aware on-target bonus preregistration

**HYPOTHESIS.** V21 raises distance penalty from 30 to 50, directly changing
the relative strength of the fixed on-target bonus 150. Its prior rejection
under V19 therefore does not identify the coefficient under the new score.
Keep distance 50, no Fertilizer application, global matching and every V21
economic/worker/animal policy fixed.

Vary only `TASK_ON_TARGET_BONUS = 0,50,100,150,200,300,500` on virgin TRAIN12
131000–131011 versus frozen V21, both seats and 12 workers. Bonus 150 must
reproduce V21 exactly. Collect only cheap MOVE diagnostics. A changed value
advances only with positive paired mean, trimmed mean and median and more
positive than negative seeds; LCB95 > 0 is strong. Extend only if a boundary
wins robustly. Validation 132000–132049 and Holdout 133000–133099 stay closed.

## Scheduler V9 — TRAIN12 rejection

No changed on-target bonus passes under V21. Bonus 50 has +$229.79 mean and
+$155.05 trimmed mean but -$160.75 median, negative LCB and 6/6 signs. All
other changed values are negative; control 150 reproduces V21 exactly. Close
Scheduler V9 without TRAIN25, Validation or Holdout.

## Scheduler V10 — V21-aware exact matching preregistration

**HYPOTHESIS.** Exact full-turn matching under V19 produced 20/5 positive signs
and positive median but failed trimmed mean because of rare tails. V21 both
removes Fertilizer-application tasks and raises distance penalty to 50, changing
the optimized task portfolio and score. Re-test only the unchanged binary exact
matcher against the new frozen champion; this is a new interaction family, not
tuning on Scheduler V6 data.

Run exact matching on virgin TRAIN12 134000–134011 versus frozen V21, both
seats and 12 workers, with cheap MOVE diagnostics. It advances only with
positive paired mean, trimmed mean and median and more positive than negative
seeds; LCB95 > 0 is strong. Validation 135000–135049 and Holdout
136000–136099 remain closed.

## Scheduler V10 — TRAIN12 rejection

Exact matching again fails robustness under V21: -$824.75 paired mean,
+$762.95 trimmed mean, +$716 median, -$4,447.41 LCB95 and 8/4 signs. A rare
catastrophic seed overwhelms otherwise positive typical outcomes, matching the
failure mechanism seen in Scheduler V6. Close Scheduler V10 without TRAIN25,
Validation or Holdout. Do not continue static-score matching variants without
a new causal mechanism that explicitly prevents these strategic bifurcations.

## V21 radiography and Workers V9 preregistration

Two already-open diagnostic seeds show V21 fills all 25 tiles with Melon by
day 3 and deploys almost all opening cash, so opening capital is no longer the
visible bottleneck. The first Melon harvest then reduces mean productive tiles
from 25 on day 10 to 17 on day 11 and only 8 on day 13, despite cash rising to
about $7.1k–11.1k. Worker count is only 3–4 until the promoted seven-worker
floor starts on day 15; productive tiles then recover to about 21–23. This
identifies refill action capacity, not liquidity, as the causal candidate.

Keep floor 7 and end day 27 fixed. Vary only
`ANIMAL_PHASE_HIRE_MIN_DAY = 9,10,11,12,13,14,15` on virgin TRAIN12
137000–137011 versus frozen V21, both seats and 12 workers. Day 15 must
reproduce V21 exactly. Record cheap daily workers, cash, productive tiles and
MOVE/DIG/PLANT/WATER/HARVEST through day 16. A changed value advances only
with positive paired mean, trimmed mean and median and more positive than
negative seeds; LCB95 > 0 is strong. Extend if boundary 9 wins robustly.
Validation 138000–138049 and Holdout 139000–139099 remain closed.

## Scheduler V6 — TRAIN25 rejection

Exact matching does not survive robust TRAIN25 confirmation: +$439.32 paired
mean, -$107.59 trimmed mean, +$910 median, -$3,399.86 LCB95 and 20/5 signs.
The opposing +$70k and -$44k game tails show that maximizing the whole task
portfolio can trigger rare strategic bifurcations. Close Scheduler V6 without
Validation or Holdout; frozen V19 remains champion. The majority-positive
signal motivates a separate conservative hypothesis that preserves V19's
selected task set and changes only its worker-to-task mapping.

## Scheduler V7 — selected-task worker reassignment preregistration

**HYPOTHESIS.** Scheduler V6's rare catastrophic tails come from allowing the
optimizer to replace V19's task portfolio. Preserve exactly the tasks selected
by V19's promoted global greedy loop, then maximize only their compatible
worker mapping using the unchanged distance-30/on-target-150 score. The
original greedy mapping proves a complete feasible assignment exists, so this
step cannot drop a selected task. All economy, inventory, priorities and
market decisions remain fixed.

Execute the sole binary candidate on virgin TRAIN12 119000–119011 versus
frozen V19, both seats and 12 workers, with cheap MOVE diagnostics. It advances
only with positive paired mean, trimmed mean and median and more positive than
negative seeds; LCB95 > 0 is strong. Validation 120000–120049 and Holdout
121000–121099 remain closed.

## Scheduler V7 — TRAIN12 rejection

Reassigning only V19's selected task set loses clearly: -$668.25 paired mean,
-$650.75 trimmed mean, -$642 median, -$1,093.12 LCB95 and 2/10 signs. It also
adds about 13.6 MOVEs per game. Close Scheduler V7 without TRAIN25, Validation
or Holdout. Together with V5/V6, this closes the current static-score scheduler
subfamily: neither recalibrating the local bonus nor optimizing the full or
fixed task matching improves robust final money beyond V19.

## Scheduler V4 — TRAIN25 result and Validation preregistration

Penalty 30 confirms on full TRAIN25 at +$4,510.00 paired mean, +$3,550.89
trimmed mean, +$1,018.50 median, +$1,039.26 LCB95 and 23/2 signs. Run this
sole locked candidate once on Validation 111000–111049 versus frozen V18,
both seats, 12 workers and no telemetry. It advances only if LCB95, paired
mean, trimmed mean and median are positive, positive seeds exceed negatives
and game win rate exceeds 50%. Holdout 112000–112099 remains closed.

## Scheduler V4 — Validation result and Holdout preregistration

Penalty 30 passes Validation 111000–111049 at +$2,787.04 paired mean,
+$2,199.92 trimmed mean, +$693.75 median, +$625.29 LCB95, 42/8 signs and
81% game win rate. Run the unchanged candidate once on Holdout
112000–112099 versus frozen V18, both seats, 12 workers and no telemetry.
Promote only if LCB95, paired mean, trimmed mean and median are positive,
positive seeds exceed negatives and game win rate exceeds 50%.

## Scheduler V4 — Holdout result and Baseline V19 promotion

Penalty 30 passes virgin Holdout 112000–112099 at +$2,311.53 paired mean,
+$2,190.02 trimmed mean, +$658.00 median, +$773.12 LCB95, 80/20 signs and
75.5% game win rate. Promote `TASK_DISTANCE_PENALTY = 30` while keeping every
other V18 setting unchanged. Frozen `baselines/baseline_v19.py` and
`submission.py` are byte-identical at SHA-256
`E5E2DEC4EF1998EB4DA7DC6E81D62E7B4C10860644400865A1A810ED2A865FC5`.
Baseline V18 remains preserved at its prior hash. A two-seed modular-vs-V19
smoke test on already-open seeds 112000–112001 reproduces zero paired margin.

## Scheduler V5 — V19-aware on-target bonus preregistration

**HYPOTHESIS.** The on-target bonus was rejected under V17's sequential
assignment and distance penalty 15. Global worker-task matching plus the
promoted distance penalty 30 materially changes the pairwise task scores, so
the old bonus 150 is no longer assumed optimal.

Keep global matching enabled, distance penalty 30 and every V19 economic,
worker, land, animal and priority setting fixed. Vary only
`TASK_ON_TARGET_BONUS = 0,50,100,150,200,300,500` on virgin TRAIN12
113000–113011 versus frozen V19, both seats and 12 workers. Bonus 150 must
reproduce V19 exactly. Collect only cheap MOVE diagnostics. A changed value
advances only with positive paired mean, trimmed mean and median and more
positive than negative seeds; LCB95 > 0 is strong. Extend only if a boundary
wins robustly. Validation 114000–114049 and Holdout 115000–115099 stay closed.

## Scheduler V5 — TRAIN12 rejection

No changed on-target bonus passes the TRAIN filter under V19. Bonus 300 has
+$1,155.58 paired mean and +$894.80 trimmed mean, but -$187.75 median,
-$213.23 LCB95 and only 5/7 signs. Bonuses 0, 50, 100, 200 and 500 are
negative; control 150 reproduces V19 exactly. Close Scheduler V5 without
TRAIN25, Validation or Holdout. Reduced MOVE counts alone again do not imply
higher reward: bonus 500 saves about 267 MOVEs per game but loses $3,503.

## Market V2 — planned-sale budget credit preregistration

**HYPOTHESIS.** V19 queues periodic sales before hires, seeds, animals and feed,
but plans all later orders against pre-sale cash. The engine executes market
orders sequentially, so this can delay productive reinvestment even though the
sale proceeds are available before the purchase order. Credit a fraction of
the current spot value of already-queued sales only in the planner's virtual
same-turn budget; the engine remains authoritative and rejects any purchase
that actual price erosion cannot fund.

Vary only `PLANNED_SALE_BUDGET_FRACTION = 0,0.25,0.50,0.75,1.0` on virgin
TRAIN12 122000–122011 versus frozen V19, both seats and 12 workers. Zero must
reproduce V19 exactly; 1.0 is the natural full-credit boundary and values above
it are invalid leverage. A changed value advances only with positive paired
mean, trimmed mean and median and more positive than negative seeds; LCB95 > 0
is strong. Validation 123000–123049 and Holdout 124000–124099 remain closed.

## Market V2 — TRAIN12 rejection

No planned-sale credit fraction passes TRAIN. Fractions 0.25–1.00 all have
-$446.25 trimmed mean, -$909.25 median and 3/9 signs; their superficially
positive means (+$754 to +$806) depend on a jackpot. Zero reproduces V19
exactly. Close Market V2 without TRAIN25, Validation or Holdout. Same-turn
liquidity is not sufficient evidence for productive reinvestment under the
current purchase policy.

## Economy V5 — V19-aware Fertilizer ablation preregistration

**HYPOTHESIS.** Disabling Fertilizer application narrowly missed promotion
against V7: TRAIN and Validation were positive, while Holdout retained positive
mean/trimmed/median and 67/33 signs but had LCB95 -$30.58. V18/V19 changed task
assignment and routing substantially, so the action cost of Fertilizer pickup
and application is a new interaction. This does not reuse or tune on the old
Holdout: it repeats the original binary question against the new champion on
independent data.

Run only `ENABLE_FERTILIZER_APPLICATION=False` versus frozen V19 directly on
virgin TRAIN25 125000–125024, both seats, 12 workers and no telemetry. Keep Cow
production, Fertilizer collection/sales, crops, market, workers and every V19
setting unchanged. It advances only if paired mean, trimmed mean and median are
positive and positive seeds exceed negatives; LCB95 > 0 is strong. Validation
126000–126049 and Holdout 127000–127099 remain closed.

## Economy V5 — TRAIN25 result and Validation preregistration

Disabling Fertilizer application passes full TRAIN25 at +$611.54 paired mean,
+$663.72 trimmed mean, +$674.50 median, +$250.19 LCB95 and 20/5 signs. Lock
the sole candidate CSV at SHA-256
`BA6AB424A6C3379BE994042197DC196B388327B6AF32172CEB8C01315B95A6FA`.
Run it once on virgin Validation 126000–126049 versus frozen V19, both seats,
12 workers and no telemetry. Advance only if LCB95, paired mean, trimmed mean
and median are positive, positive seeds exceed negatives and game win rate
exceeds 50%. Holdout 127000–127099 remains closed.

## Economy V5 — Validation result and Holdout preregistration

No-Fertilizer-application passes virgin Validation 126000–126049 at +$886.90
paired mean, +$656.58 trimmed mean, +$541 median, +$310.55 LCB95, 38/12 signs
and 73% game win rate. Run the unchanged sole candidate once on Holdout
127000–127099 versus frozen V19, both seats, 12 workers and no telemetry.
Promote only if LCB95, paired mean, trimmed mean and median are positive,
positive seeds exceed negatives and game win rate exceeds 50%. No Fertilizer
variant may be adjusted from this Holdout.

## Market V5 — Holdout result and Baseline V23 promotion

Batch 50 passes virgin Holdout 148000–148099 at +$2,523.28 paired mean,
+$2,579.90 trimmed mean, +$2,584.50 median, +$2,387.40 LCB95, 99/1 signs
and 97.5% game win rate. Promote `SELL_MAX_UNITS_PER_ITEM = 50` while keeping
hourly cadence, total-shed threshold 10, terminal liquidation and every V22
production policy unchanged. The extreme individual-game pair cancels within
its seed and does not drive paired or trimmed results. Baseline V22 remains
preserved; the V23 SHA is recorded after the reproducible build.

Frozen `baselines/baseline_v23.py` and `submission.py` are byte-identical at
SHA-256 `FB1BC1FCBC90269AB9E0F63DAD1A44B1CF7693637C84E6D28B86AE528981B4A0`.

## V23 market radiography and Market V6 preregistration

A four-game telemetry replay on already-open Holdout seeds 148000–148001
reproduces V23 with zero paired margin. The candidate averages 439.25 market
orders per game but never fills the ten-order per-turn cap, so sale-order
crowding is rejected as the next bottleneck. It issues 73.25 SELL, 55 BUY_SEED,
13 BUY_ANIMAL, 131 HIRE and, most notably, 167 BUY_PRODUCT orders per game.
Average product spend is about $29,180, overwhelmingly feed Wheat. The promoted
buffer covers two units per animal, yet its refill condition can fire every
hour after consumption.

**HYPOTHESIS.** Replenishing the unchanged two-day Wheat buffer less frequently
can buy at better times and avoid needless intra-day churn without starving
Cows. Vary only `ANIMAL_FEED_PURCHASE_INTERVAL_HOURS = 1,2,3,4,6,8,12,24` on
virgin TRAIN12 149000–149011 versus frozen V23, both seats and 12 workers.
Interval 1 must reproduce V23 exactly. Keep buffer 2, feed/pickup priorities,
Cow capacity, hourly product sales, batch 50 and every scheduler/crop setting
fixed. A changed value advances only with positive paired mean, trimmed mean
and median and more positive than negative seeds; LCB95 > 0 is strong. Extend
only if an interior search is justified; 1 and 24 are natural cadence bounds.
Validation 150000–150049 and Holdout 151000–151099 stay closed.

## Market V6 — coarse TRAIN12 result and fine-grid preregistration

Feed-purchase cadence has a real but discontinuous effect. Interval 6 leads at
+$1,471.17 paired mean, +$1,633.75 trimmed mean, +$1,769.75 median,
+$627.61 LCB95 and 10/2 signs. Intervals 8 and 12 also pass at +$820.38 and
+$903.38 mean; interval 3 passes robust metrics but has negative LCB. Control
1 is exact, intervals 2 and 4 are negative, and daily-only interval 24 loses
-$1,196.88.

Do not select interval 6 before resolving the discrete neighborhood. Reuse the
same TRAIN12 149000–149011 results for 6, 8 and 12 and execute only intervals
5, 7, 9 and 10. Keep every other V23 setting fixed. Select at most the robust
interior optimum/plateau for TRAIN25; Validation and Holdout remain closed.

## Market V6 — fine-grid result and TRAIN25 preregistration

Interval 6 remains the robust interior maximum. Its immediate neighbors are
lower: interval 5 gives +$643.88 and interval 7 +$213.21; intervals 8 and 9
give +$820.38 and +$996.08, while 10 is neutral. Select only interval 6 for
TRAIN25 and lock its TRAIN12 CSV at SHA-256
`999871B212AAD91B1FB8EEC67E9BE05664F6286D03E2C2565078E96EA3825490`.
Reuse seeds 149000–149011 and execute only 149012–149024. Advance only if
paired mean, trimmed mean and median remain positive and positive seeds exceed
negatives; LCB95 > 0 is strong. Do not open Validation or Holdout yet.

## Market V3 — Holdout result and Baseline V22 promotion

Interval 1 passes virgin Holdout 142000–142099 at +$3,073.62 paired mean,
+$3,077.78 trimmed mean, +$3,043.50 median, +$3,015.48 LCB95, 100/0 signs
and 98.5% game win rate. Promote `SELL_INTERVAL_HOURS = 1` while keeping the
minimum shed threshold 10, per-item batch limit 15, forced terminal sale and
every V21 production policy unchanged. Frozen `baselines/baseline_v22.py` and
`submission.py` are byte-identical at SHA-256
`93013E969A497C7740A00989119061F7A94395A93DD41A332B1659E9B1057C93`.
Baseline V21 remains preserved. Compilation, all 39 tests and a two-seed
modular-vs-V22 smoke on already-open 142000–142001 pass with zero paired
margin.

## Market V4 — V22 periodic-sale threshold preregistration

**HYPOTHESIS.** V22 won by entering the market every hour but still waits until
the total shed inventory reaches ten. Lower thresholds could capture high
pre-rival prices and liquidity earlier; higher thresholds test whether the
winning effect instead requires meaningful batches. Recalibrate only this
activation threshold under the promoted one-hour cadence.

Vary `SELL_MIN_SHED_TOTAL = 1,3,5,8,10,15,20,30,50` on virgin TRAIN12
143000–143011 versus frozen V22, both seats and 12 workers. Threshold 10 must
reproduce V22 exactly. Keep interval 1, batch limit 15, terminal liquidation,
all market purchase logic, production, animals, workers and scheduler fixed.
A changed value advances only with positive paired mean, trimmed mean and
median and more positive than negative seeds; LCB95 > 0 is strong. Extend only
if an upper boundary wins robustly; 1 is the natural lower boundary. Validation
144000–144049 and Holdout 145000–145099 stay closed.

## Market V4 — TRAIN12 rejection

No sale-activation threshold passes the V22 TRAIN filter on seeds
143000–143011. Thresholds 1, 3 and 5 share a tiny +$1.71 mean but -$1.85
trimmed mean, zero median, -$7.78 LCB95 and 1/4/7 signs. Threshold 8 is neutral
and control 10 is exact. Higher thresholds are consistently harmful: 15 loses
-$552.75, 20 loses -$712.75, 30 loses -$3,985.62 and 50 loses -$19,104.58,
all with 0/12 signs. Close Market V4 without TRAIN25, Validation or Holdout.

## Market V5 — V22 per-product sale-batch preregistration

**HYPOTHESIS.** V22 now attempts a sale every hour but can sell up to 15 units
of each product per activation. Smaller lots may preserve price while town
consumption replenishes demand; larger lots may win the race to liquidate
before the opponent. This is distinct from the rejected total-shed activation
threshold.

Vary only `SELL_MAX_UNITS_PER_ITEM = 1,2,3,5,8,10,15,20,30` on virgin TRAIN12
146000–146011 versus frozen V22, both seats and 12 workers. Batch 15 must
reproduce V22 exactly. Keep interval 1, total-shed threshold 10, terminal sale,
all purchases, production, animals, workers and scheduler fixed. A changed
value advances only with positive paired mean, trimmed mean and median and more
positive than negative seeds; LCB95 > 0 is strong. Extend only if upper batch
30 wins robustly; batch 1 is the natural lower boundary. Validation
147000–147049 and Holdout 148000–148099 stay closed.

## Market V5 — initial TRAIN12 result and upper-grid preregistration

The per-product batch grid has a strong monotonic region around and above the
V22 control. Batch 20 yields +$1,119.62 paired mean, +$1,109.55 trimmed mean,
+$1,097.25 median, +$1,032.30 LCB95 and 12/0 signs. Upper-bound batch 30
improves to +$2,077.25 mean, +$2,081.65 trimmed, +$2,054 median,
+$1,925.16 LCB95 and 12/0 signs. Every batch below control 15 is negative,
reaching -$15,665 at batch 1.

Do not select boundary 30. Reuse the same TRAIN12 146000–146011 results and
execute only batches 40, 50, 75 and 100, where 100 is the natural shed-capacity
boundary. Keep every other V22 setting fixed. If 100 remains the robust winner,
it can be selected because no larger executable batch exists; otherwise choose
at most the robust interior optimum/plateau for TRAIN25. Validation and Holdout
remain closed.

## Economy V5 — Holdout result and Baseline V20 promotion

No-Fertilizer-application passes virgin Holdout 127000–127099 at +$586.32
paired mean, +$584.00 trimmed mean, +$447 median, +$379.64 LCB95, 68/32 signs
and 67% game win rate. Promote `ENABLE_FERTILIZER_APPLICATION=False` while
keeping Fertilizer collection and sales plus every other V19 setting intact.
Frozen `baselines/baseline_v20.py` and `submission.py` are byte-identical at
SHA-256
`71967F9AD71EE4ECF0A9EAFE8415430FFBD5B8EAF871110E42B937F69311BF31`.
Baseline V19 remains preserved. Compilation, all 39 tests and a two-seed
modular-vs-V20 smoke on already-open 127000–127001 pass with zero paired
margin.

## Scheduler V8 — V20-aware distance recalibration preregistration

**HYPOTHESIS.** V20 removes crop-Fertilizer application and shed pickup tasks,
changing the spatial task set for which V19 selected distance penalty 30.
Recalibrate only this coefficient while keeping no-Fertilizer application,
global matching, on-target bonus 150 and every economic/animal/worker setting
fixed.

Vary `TASK_DISTANCE_PENALTY = 15,20,25,30,35,40,50` on virgin TRAIN12
128000–128011 versus frozen V20, both seats and 12 workers. Penalty 30 must
reproduce V20 exactly. Collect only cheap MOVE diagnostics. A changed value
advances only with positive paired mean, trimmed mean and median and more
positive than negative seeds; LCB95 > 0 is strong. Extend only if a boundary
wins robustly. Validation 129000–129049 and Holdout 130000–130099 stay closed.

## Scheduler V8 — initial TRAIN12 result and upper-grid preregistration

Penalty 50 is a robust upper-bound winner at +$2,632.17 paired mean,
+$2,320.95 trimmed mean, +$2,021 median, +$1,760.70 LCB95 and 12/0 signs.
Control 30 reproduces V20; all tested values 15–40 are negative. Do not select
the boundary. On the same TRAIN12 128000–128011, reuse 30/50 and execute only
penalties 60, 70, 80 and 100 with every other setting fixed. If the maximum
remains at 100, extend again; otherwise select at most the robust interior
maximum/plateau for TRAIN25. Validation and Holdout remain closed.

## Scheduler V6 — exact global matching preregistration

**HYPOTHESIS.** V18/V19 greedily select the best remaining worker-task pair.
That pair can reserve a task or worker and reduce the total score of the full
turn. Replace only that selection step with a dynamic program that maximizes
assignment count and then the sum of the unchanged V19 pair scores across the
complete turn. Retain distance 30, on-target bonus 150, inventory feasibility,
task priorities and every economic policy exactly.

A two-seed diagnostic on already-open 113000–113001 changes behavior and gives
+$206.75 paired mean, but is not selection evidence. Execute the sole binary
candidate on virgin TRAIN12 116000–116011 versus frozen V19, both seats and
12 workers, with cheap MOVE diagnostics. It advances only with positive paired
mean, trimmed mean and median and more positive than negative seeds; LCB95 > 0
is strong. Validation 117000–117049 and Holdout 118000–118099 remain closed.

## Scheduler V6 — TRAIN12 result and TRAIN25 preregistration

Exact turn-level matching passes the TRAIN12 gate at +$3,909.58 paired mean,
+$1,122.60 trimmed mean, +$985.75 median and 11/1 signs. Its LCB95 is
-$1,823.64 because the raw mean contains a +$70k game outlier; the robust
statistics remain positive, so the preregistered rule requires confirmation
rather than rejection. Lock the candidate CSV at SHA-256
`649DC3418B8F6B3D7AB16406E6B4391E91F66BE0A71FD2102F77F1590928202C`.
Execute only missing TRAIN seeds 116012–116024 and combine with the locked
slice. Advance only if paired mean, trimmed mean and median remain positive
and positive seeds exceed negatives. Do not open Validation or Holdout yet.

## Workers V9 — TRAIN12 rejection

Advancing V21's seven-worker animal-phase floor from day 15 to any day 9–14
fails the preregistered TRAIN filter on seeds 137000–137011. The best changed
value is day 10 at -$1,147.50 paired mean, -$1,238.70 trimmed mean,
-$1,285 median, -$1,789.16 LCB95 and 2/10 signs. Day 14 is an especially clean
one-day ablation because V21 already applies the same floor from day 15; it
loses -$2,175.92 with 0/12 signs. Earlier starts increase productive occupancy
but reduce final money. Close the entire family without TRAIN25, Validation or
Holdout; blocks 138000 and 139000 remain unopened and unavailable for tuning.

## Market V3 — V21 periodic-sale-interval preregistration

**HYPOTHESIS.** V21 sells every six hours once the shed contains at least ten
items, while the town consumes market inventory every four hours. The fixed
cadence trades reinvestment liquidity against market-price recovery and has
not been calibrated under the modern high-output Cow/Melon policy. V21's
already-open radiography records roughly $80k of cumulative sales by day 29,
so this is a potentially material structural axis.

Vary only `SELL_INTERVAL_HOURS = 2,3,4,6,8,12,24` on virgin TRAIN12
140000–140011 versus frozen V21, both seats and 12 workers. Interval 6 must
reproduce V21 exactly. Keep the shed threshold, per-item batch limit, terminal
liquidation, production, animals, workers and scheduler unchanged. A changed
value advances only with positive paired mean, trimmed mean and median and more
positive than negative seeds; LCB95 > 0 is strong. Extend only if a boundary
wins robustly. Validation 141000–141049 and Holdout 142000–142099 stay closed.

## Market V3 — initial TRAIN12 result and lower-bound preregistration

The initial interval grid is exceptionally coherent. Relative to V21, interval
2 yields +$2,043.50 paired mean, +$2,056.70 trimmed mean, +$2,048 median,
+$1,890.60 LCB95 and 12/0 signs. Intervals 3 and 4 also pass strongly at
+$1,732.54 and +$1,215.75 mean respectively; control 6 is exact, while 8, 12
and 24 degrade monotonically to -$1,631.54, -$5,862 and -$15,100.25.

Because interval 2 is the robust lower-bound winner, do not select it yet.
Reuse all existing results on TRAIN12 140000–140011 and execute only the final
feasible lower neighbor, `SELL_INTERVAL_HOURS = 1`, with every other V21
setting fixed. One hour is the natural boundary, so no further lower extension
exists. After this result, advance at most the robust optimum/plateau to
TRAIN25; Validation and Holdout remain closed.

## Market V3 — lower-bound result and TRAIN25 preregistration

Interval 1 improves again to +$3,074.62 paired mean, +$3,137.65 trimmed mean,
+$3,140.50 median, +$2,835.71 LCB95 and 12/0 signs. It is the natural minimum
interval and therefore closes the boundary search. Select interval 1 as the
sole TRAIN25 candidate and lock its TRAIN12 CSV at SHA-256
`A49A7074C2D8E1E55D111A3DC8E8605446E10E8E8BD9A80279E01859726B2BA6`.
Reuse seeds 140000–140011, execute only 140012–140024, and combine them. It
advances only if paired mean, trimmed mean and median remain positive and
positive seeds exceed negatives; LCB95 > 0 is strong. Do not open Validation
or Holdout yet.

## Market V3 — TRAIN25 result and Validation preregistration

The locked interval-1 candidate passes TRAIN25 140000–140024 at +$3,046.40
paired mean, +$3,071.35 trimmed mean, +$2,975 median, +$2,907.80 LCB95 and
25/0 signs with 100% game win rate. Lock the combined TRAIN CSV at SHA-256
`8BE85DB71284FE98385D951930CB0AE00C4971E2877B6EA9BBBB425B93226E78`.
Run this sole unchanged candidate once on virgin Validation 141000–141049
versus frozen V21, both seats, 12 workers and no telemetry. Advance only if
LCB95, paired mean, trimmed mean and median are positive, positive seeds exceed
negatives and game win rate exceeds 50%. Holdout 142000–142099 remains closed.

## Market V3 — Validation result and Holdout preregistration

Interval 1 passes virgin Validation 141000–141049 at +$3,023.55 paired mean,
+$3,028.10 trimmed mean, +$3,019 median, +$2,943.66 LCB95, 50/0 signs and 98%
game win rate. Run the unchanged sole candidate once on virgin Holdout
142000–142099 versus frozen V21, both seats, 12 workers and no telemetry.
Promote only if LCB95, paired mean, trimmed mean and median are positive,
positive seeds exceed negatives and game win rate exceeds 50%. No sale-policy
variant may be adjusted from this Holdout.
## Market V10 — V26-aware feed-purchase horizon TRAIN12 and TRAIN25 preregistration

The exact horizon-5 control reproduces frozen V26 on TRAIN12 164000–164011.
Horizon 7 is the only material candidate passing the preregistered TRAIN gate:
+$468.79 paired mean, +$658.05 trimmed mean, +$671.75 median, -$28.56
LCB95 and 11/1 signs. Horizons 0, 3 and 4 pass the literal gate but are weak
(at most +$89.46 mean, all negative LCB95) and are dominated by horizon 7.
Horizons 9 and 12 have positive medians but negative raw means (-$540.38 and
-$3,721.92) due to catastrophic tail losses, so they fail and close the upper
extension. Horizon 6 also fails.

Select horizon 7 as the sole TRAIN25 candidate and lock its TRAIN12 CSV at
SHA-256 `2DFF04BF6F10F2EB97BA4D603D5757BDC08C8D77FAF8E25107B858FEEF594A81`.
Reuse seeds 164000–164011, execute only 164012–164024, and combine them.
Advance only if paired mean, trimmed mean and median remain positive and
positive seeds exceed negatives; LCB95 > 0 is strong. Do not open Validation
165000–165049 or Holdout 166000–166099 yet.
## Market V10 — TRAIN25 result and Validation preregistration

Feed-purchase horizon 7 passes full TRAIN25 164000–164024 at +$329.56 paired
mean, +$529.09 trimmed mean, +$679.50 median, -$191.40 LCB95, 22/3 signs and
84% game win rate. The effect is promising but not yet statistically strong.
Lock the combined TRAIN CSV at SHA-256
`2507676678C222DB6D7059B510A9B1E6E823BA905FC3835EAB591ABA52B2CF36`.
Run this sole unchanged candidate once on virgin Validation 165000–165049
versus frozen V26, both seats, 12 workers and no telemetry. Advance only if
LCB95, paired mean, trimmed mean and median are positive, positive seeds exceed
negatives and game win rate exceeds 50%. Holdout 166000–166099 remains closed.
## Market V10 — Validation result and Holdout preregistration

Feed-purchase horizon 7 passes virgin Validation 165000–165049 at +$629.90
paired mean, +$700.77 trimmed mean, +$757.50 median, +$390.11 LCB95, 45/5
signs and 86% game win rate. Run the unchanged sole candidate once on virgin
Holdout 166000–166099 versus frozen V26, both seats, 12 workers and no
telemetry. Promote only if LCB95, paired mean, trimmed mean and median are
positive, positive seeds exceed negatives and game win rate exceeds 50%. No
feed-horizon variant may be adjusted from this Holdout.
## Market V10 — Holdout result and Baseline V27 promotion

Feed-purchase horizon 7 passes virgin Holdout 166000–166099 at +$589.31
paired mean, +$647.04 trimmed mean, +$769 median, +$393.58 LCB95, 92/8
signs and 87.5% game win rate. Promote only
`ANIMAL_FEED_PURCHASE_MIN_DAYS_LEFT = 7` over frozen V26. Preserve V26,
regenerate `submission.py`, freeze `baselines/baseline_v27.py`, verify their
byte equality at SHA-256
`C67A179869E2A54436F4843847C28ABCE09368AE2CBB0491F4C65A985C2268A5`.
## V27 radiography, pasture-layout diagnostic and Market V11 preregistration

Baseline V27 is frozen and verified at SHA-256
`C67A179869E2A54436F4843847C28ABCE09368AE2CBB0491F4C65A985C2268A5`;
39 tests pass and modular versus V27 is exact on reused Holdout seeds. Its
radiography on already-open 166000–166001 averages 35 Wheat plantings, 112
Wheat harvested, $3,619.50 product spend, 45 Wheat sold, 179 feeds, 179 Milk,
176 Fertilizer, 1,801 MOVE and 681 PASS actions per agent-side.

The pasture-layout diagnostic found that row-major task truncation clusters
Cows far from the shed (mean distance 4.77), but nearest-empty selection changes
only one late Cow under actual tile availability, raises MOVE by 34, loses six
Milk and loses both reused seeds by -$1,096.50 paired mean. This diagnostic is
not selection evidence and opens no fresh block; park the layout hypothesis.

**Market V11 hypothesis.** V27 can sell Wheat while its feed-purchase window is
still open because `_sell` reserves exactly two units per animal. With new
homegrown Wheat, independently recalibrate only
`ANIMAL_WHEAT_SELL_RESERVE_PER_ANIMAL = 0,1,2,3,4,5,7,10` on virgin TRAIN12
167000–167011 versus frozen V27, both seats and 12 workers. Reserve 2 must
reproduce V27 exactly. Keep Wheat crop weight 1.60, purchase horizon 7,
purchase cadence 6/phase 0, purchase buffer 2 and all other settings fixed.
A changed value advances only with positive paired mean, trimmed mean and
median and more positive than negative seeds; LCB95 > 0 is strong. If upper
boundary 10 wins robustly, extend upward on the same TRAIN12. Validation
168000–168049 and Holdout 169000–169099 stay closed.
## Market V11 — TRAIN12 result and TRAIN25 preregistration

Reserve values 3, 4, 5, 7 and 10 produce the exact same policy on TRAIN12
167000–167011: +$160.79 paired mean, +$142.50 trimmed mean, +$59.50 median,
+$38.23 LCB95 and 7/2/3 signs. Reserve 2 is the exact V27 control. Lower
reserves are decisively harmful: reserve 1 loses -$2,011.88 and reserve 0
loses -$10,781.79, confirming that premature feed liquidation breaks the Cow
pipeline.

The upper boundary does not win; it is part of an exact plateau. Select reserve
3, the minimum intervention crossing that plateau, as the sole TRAIN25
candidate. Lock its TRAIN12 CSV at SHA-256
`123CA86107929365B9DB5955230C2906EC390599BDA61EFF6B57A830536A99F6`,
reuse 167000–167011 and execute only 167012–167024. Advance only if paired
mean, trimmed mean and median stay positive and positive seeds exceed negative;
LCB95 > 0 is strong. Validation and Holdout remain closed.
## Market V11 — TRAIN25 rejection

Reserve 3 fails to confirm on full TRAIN25 167000–167024: -$16.02 paired
mean, +$55.93 trimmed mean, $0 median, -$214.59 LCB95 and 12/7/6 signs.
Although most changed seeds are nonnegative, the preregistered positive-median
gate fails and the raw effect is negative. Close Market V11 without opening
Validation 168000–168049 or Holdout 169000–169099; V27 remains champion and
reserve 2 stays unchanged.

## Animals V19 — pre-reserved early Cow pasture slots preregistration

**HYPOTHESIS.** V27 makes its Cow branch eligible on day 6, but its opening
fills all 25 tiles with Melon by day 3. On reused radiography seeds, the first
Cow is consequently not placed until day 12, forfeiting roughly six days of
Milk, Fertilizer and care compounding. Reserving a small number of crop slots
may be worth the lost Melon if it lets Pastures and Cows enter immediately.

Vary only `EARLY_PASTURE_RESERVED_TILES = 0,1,2,3,4,6,8` on virgin TRAIN12
170000–170011 versus frozen V27, both seats and 12 workers. Zero must reproduce
V27 exactly. A reserved tile is deterministically excluded from PLANT tasks
only before `COW_BRANCH_MIN_DAY = 6`; from day 6 normal Pasture/Cow logic is
unchanged. Keep Cow capacities 8/13, full-capacity day 15, all crop scores,
workers, feed, market, land and scheduler settings fixed. Record paired metrics
and cheap Cow timing/output diagnostics. A changed value advances only with
positive paired mean, trimmed mean and median and more positive than negative
seeds; LCB95 > 0 is strong. Eight is the natural boundary because early Cow
capacity is eight. Validation 171000–171049 and Holdout 172000–172099 stay
closed.
## Animals V19 — TRAIN12 rejection

Every nonzero early-pasture reservation fails on TRAIN12 170000–170011.
Reserving two tiles loses -$812.17 mean, -$766.90 trimmed mean, -$712.50
median and all 12 seeds; losses then grow monotonically to -$7,707.62 at eight
tiles. One reserved tile has +$114 median and 7/5 signs, but -$1,017.33 raw
mean and -$113.05 trimmed mean because of a severe downside seed, so it also
fails the preregistered gate. The sacrificed Melon pipeline is worth more than
the advanced Cow capacity. Close without TRAIN25, Validation or Holdout.

## Animals V20 — V27-aware mature Cow capacity preregistration

**HYPOTHESIS.** The mature target of 13 Cows was selected under V14/V15 before
Crops V1 taught the policy to grow Wheat for feed and before the V27 purchase
horizon. Feed economics and crop/animal tile competition have therefore
changed enough to justify one clean interaction recalibration.

Vary only `MAX_COWS = 10,11,12,13,14,15,16,18` on virgin TRAIN12
173000–173011 versus frozen V27, both seats and 12 workers. Capacity 13 must
reproduce V27 exactly. Keep early capacity 8, full-capacity day 15, Cow entry
day 6, all Wheat/feed parameters, workers, land, market and scheduler fixed.
A changed capacity advances only with positive paired mean, trimmed mean and
median and more positive than negative seeds; LCB95 > 0 is strong. If boundary
18 wins robustly, extend upward on the same TRAIN12. Validation 174000–174049
and Holdout 175000–175099 remain closed.
## Animals V20 — initial TRAIN12 result and neighbor preregistration

The V27-aware Cow-capacity grid finds a new upper region. Capacity 16 leads at
+$1,065.83 paired mean, +$1,225.50 trimmed mean, +$1,860.75 median, -$240.51
LCB95 and 8/4 signs. Capacity 15 also passes at +$732.25 mean and +$817.90
trimmed mean. Capacity 18 degrades to +$252.25 mean with 6/6 signs and fails;
capacity 14 and every lower capacity are negative. Control 13 is exact.

Do not select 16 yet: execute only missing immediate neighbor capacity 17 on
the same TRAIN12 173000–173011, reusing all existing values. Then advance at
most the robust best candidate and a close neighbor to TRAIN25. No Validation
or Holdout block may be opened.
## Animals V20 — neighbor result and TRAIN25 selection rule

Capacity 17 gives +$1,221.12 paired mean, +$1,242.55 trimmed mean, +$1,764.50
median, -$313.19 LCB95 and 8/4 signs. It narrowly leads capacity 16 in mean
and trimmed mean, while 16 retains the better median and LCB95. Capacity 18
already fails, so the upper region is closed.

Advance only capacities 16 and 17 to TRAIN25 173000–173024. Lock their TRAIN12
CSVs at SHA-256 `AEE23C0A7D2563091FC18FA58868142112B90137C3D38AFF38B8D02CDBC567F3`
and `B22BF0ABD756DA1A9C2677951BCDDE84367D0E6F04F0350E34E2E3AA9C0176DD`.
Reuse 173000–173011 and execute only 173012–173024. If both remain eligible
and direct CI95 excludes zero, select the favored capacity. If only one remains
eligible, select it. If both remain eligible and the direct comparison is
inconclusive, select capacity 16 as the lower intervention with better observed
median/LCB95. Validation remains closed.
## Animals V20 — TRAIN25 result and Validation preregistration

Capacity 16 passes full TRAIN25 173000–173024 at +$831.04 paired mean,
+$961.43 trimmed mean, +$1,583 median, -$372.33 LCB95 and 14/11 signs.
Capacity 17 weakens to +$262.68 mean and +$281.48 trimmed mean. Direct
`PM(16)-PM(17)` is +$568.36 with median +$562.50, CI95
[-$203.65,+$1,340.37] and 18/0/7 direct signs. Because the direct interval is
inconclusive and both remain eligible, the preregistered lower-capacity
tiebreak selects 16.

Lock capacity 16's combined TRAIN CSV at SHA-256
`A660310A9A2BC994152C66AA7C8F3022DD884DE39C52D287EA1AB3E9E95FAFCF`.
Run this sole unchanged candidate once on virgin Validation 174000–174049
versus frozen V27, both seats, 12 workers and no telemetry. Advance only if
LCB95, paired mean, trimmed mean and median are positive, positive seeds exceed
negative and game win rate exceeds 50%. Holdout remains closed.
## Animals V20 — Validation result and Holdout preregistration

Mature Cow capacity 16 passes virgin Validation 174000–174049 at +$1,695.21
paired mean, +$1,795.55 trimmed mean, +$2,309.50 median, +$805.35 LCB95,
36/14 signs and 71% game win rate. Run the unchanged sole candidate once on
virgin Holdout 175000–175099 versus frozen V27, both seats, 12 workers and no
telemetry. Promote only if LCB95, paired mean, trimmed mean and median are
positive, positive seeds exceed negative and game win rate exceeds 50%. No Cow
capacity may be adjusted from Holdout.
## Animals V20 — Holdout result and Baseline V28 promotion

Mature Cow capacity 16 passes virgin Holdout 175000–175099 at +$1,077.16
paired mean, +$1,105.08 trimmed mean, +$868.50 median, +$466.61 LCB95,
58/42 signs and 57.5% game win rate. Promote only `MAX_COWS = 16` over frozen
V27, keeping early capacity 8 and full-capacity day 15. Preserve V27,
regenerate `submission.py`, freeze `baselines/baseline_v28.py`, verify byte
equality at SHA-256
`699A37CDF9705648B14E5BF19B275BAA3FA9A534AD9FE1D5289C9ACC07763941`.

## Workers V10 — Validation result and Holdout preregistration

Late worker floor 8 passes virgin Validation 177000–177049 at +$1,597.99
paired mean, +$1,565.93 trimmed mean, +$929 median, +$1,069.52 LCB95, 37/13
signs and 75% game win rate. Run this unchanged sole candidate once on virgin
Holdout 178000–178099 versus frozen V28, both seats, 12 workers and no
telemetry. Promote only if LCB95, paired mean, trimmed mean and median are
positive, positive seeds exceed negative and game win rate exceeds 50%. No
worker setting may be adjusted from Holdout.

## Workers V10 — TRAIN25 result and Validation preregistration

Floor 8 confirms on full TRAIN25 176000–176024 at +$1,877.76 paired mean,
+$1,808.83 trimmed mean, +$1,359 median, +$1,173 LCB95 and 22/3 signs. Lock
the combined TRAIN CSV at SHA-256
`7EECDBEF3DF1B27B920794110AF4539FCCB2DB7EF4568C2860C036E8C966BE46`.

Run this sole unchanged candidate once on virgin Validation 177000–177049
versus frozen V28, both seats, 12 workers and no telemetry. Advance only if
LCB95, paired mean, trimmed mean and median are positive, positive seeds exceed
negative and game win rate exceeds 50%. Holdout 178000–178099 remains closed.

## Baseline V28 verification and radiography

Baseline V28 and `submission.py` are byte-identical at SHA-256
`699A37CDF9705648B14E5BF19B275BAA3FA9A534AD9FE1D5289C9ACC07763941`.
All 39 tests pass and modular versus frozen V28 gives exact zero paired margin
on reused Holdout seeds 175000–175001.

On those same already-open seeds, moving from V27's 13-Cow policy to V28's
16-Cow policy raises mean cumulative CARE from 191 to 235, FEED from 179 to
196 and Fertilizer collection from 176 to 211 per agent-side. The late worker
floor remains seven even though this floor was last optimized for 13 Cows.

## Workers V10 — V28-aware late-floor preregistration

**HYPOTHESIS.** Three additional mature Cows materially increase late pasture,
feed, care, harvest and fertilizer work, so the seven-worker floor selected for
the smaller herd may no longer maximize final money.

**INTERVENTION.** Keep every V28 policy fixed and vary only
`ANIMAL_PHASE_HIRE_FLOOR = 6,7,8,9,10` during its existing days 15–27 on
virgin TRAIN12 176000–176011 versus frozen V28, both seats and 12 benchmark
workers. Floor 7 must reproduce V28 exactly. Collect targeted worker/animal
telemetry only; do not alter Cow capacity, Wheat/feed policy or the hire window.

**FALSIFICATION/SELECTION.** A changed floor advances only with positive paired
mean, trimmed mean and median and more positive than negative seeds; LCB95 > 0
is strong. If boundary 10 wins robustly, extend upward on the same TRAIN12.
Otherwise advance at most the robust best interior point and one close neighbor
to TRAIN25 176000–176024. Validation 177000–177049 and Holdout 178000–178099
remain unopened.

## Workers V10 — Holdout result and Baseline V29 promotion

Late worker floor 8 passes virgin Holdout 178000–178099 at +$2,005.18 paired
mean, +$1,995.25 trimmed mean, +$1,463 median, +$1,541.01 LCB95, 84/16 signs
and 79.5% game win rate. Promote only `ANIMAL_PHASE_HIRE_FLOOR = 8` over
frozen V28, keeping its days 15–27 window and every other policy fixed.
Preserve V28, regenerate `submission.py` and freeze
`baselines/baseline_v29.py`; both are byte-identical at SHA-256
`D6BFD907FE68DC5E12567D3422C38D954EC3CAD8F7D1A403C756CD8965560F43`.

All 39 tests pass and modular versus frozen V29 is exact on reused Holdout
seeds 178000–178001.

## Animals V21 — V29-aware mature Cow-capacity preregistration

**HYPOTHESIS.** Capacity 16 was selected under V28's late worker floor 7. V29
adds an eighth worker during days 15–27 and gains about $2k, so the profitable
mature herd size may have shifted upward or its downside may have changed.

**INTERVENTION.** Keep every V29 setting fixed and vary only
`MAX_COWS = 14,15,16,17,18,20` on virgin TRAIN12 179000–179011 versus frozen
V29, both seats, 12 benchmark workers and no telemetry. Capacity 16 must
reproduce V29 exactly. Early capacity remains 8 and full-capacity day remains
15.

**FALSIFICATION/SELECTION.** A changed capacity advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. Before selection, fill missing immediate neighbors around
any promising maximum. Advance at most two candidates to TRAIN25
179000–179024. Validation 180000–180049 and Holdout 181000–181099 remain
closed.

## Animals V22 — breakpoint result and rejection

Horizon 14 also reproduces V29 exactly with 16/16 bought/live Cows. Thus the
policy is flat from 7 through 14, then horizon 15 halves the herd and loses
about $12.3k. Close Animals V22 without TRAIN25, Validation or Holdout.

## Animals V23 — V29-aware full-capacity-day preregistration

**HYPOTHESIS.** Day 15 was inherited from a smaller mature herd. V29 now opens
capacity from 8 to 16 Cows and raises its worker floor from 7 to 8 on that same
day, so advancing or delaying the capacity shock may change compounding and
task congestion.

**INTERVENTION.** Keep every V29 setting fixed and vary only
`COW_FULL_CAPACITY_DAY = 12,13,14,15,16,17,18` on virgin TRAIN12
188000–188011 versus frozen V29, both seats, 12 workers and no telemetry. Day
15 must reproduce V29 exactly.

**FALSIFICATION/SELECTION.** A changed day advances only with positive paired
mean, trimmed mean and median and more positive than negative seeds; LCB95 > 0
is strong. Resolve neighbors around a promising maximum, then advance at most
two candidates to TRAIN25 188000–188024. Validation 189000–189049 and Holdout
190000–190099 remain closed.

## Animals V23 — initial TRAIN12 result and lower-grid preregistration

Full-capacity day 12 is a strong lower-boundary winner: +$3,569.58 paired mean,
+$3,627.60 trimmed mean, +$4,026 median, +$2,737.89 LCB95 and 12/0 signs.
Day 14 passes weakly at +$938.42 but has negative LCB; day 13 is negative and
days 16–18 collapse by about $11k. Do not select boundary day 12 yet. Execute
only missing days 8, 9, 10 and 11 on the same TRAIN12 188000–188011, reusing
day 12 and exact control 15. Validation and Holdout remain closed.

## Animals V23 — lower-grid result and natural-boundary preregistration

Days 8 through 12 produce the exact same strong policy and paired margins.
Execute only natural branch-boundary days 6 and 7 on the same TRAIN12. If they
join the exact plateau, select day 12 for TRAIN25 because it is the smallest
parameter change from control day 15; earlier numerically equivalent days do
not earn selection without distinct evidence. Validation/Holdout remain closed.

## Animals V23 — natural-boundary result and TRAIN25 preregistration

Days 6 and 7 join the exact day-8-through-12 plateau. Apply the preregistered
minimum-change tiebreak and select only day 12. Lock its TRAIN12 CSV at SHA-256
`D261ED53DDBC6E3DFC0C8DD5C896C9A1408EAA588FE000F1AFEB266A981C6CE2`.
Reuse 188000–188011 and execute only 188012–188024. Advance only if paired
mean, trimmed mean and median remain positive and positive seeds exceed
negative; LCB95 > 0 is strong. Validation/Holdout remain closed.

## Animals V23 — TRAIN25 result and Validation preregistration

Full-capacity day 12 confirms on TRAIN25 188000–188024 at +$3,442.08 paired
mean, +$3,545.26 trimmed mean, +$3,636 median, +$2,835.05 LCB95 and 24/1
signs. Lock the combined CSV at SHA-256
`C0082ADE61BCD840A9C5099D2EF3F3D9EFA8500BB62D398D9F9001DEA4F95475`.
Run this sole unchanged candidate once on virgin Validation 189000–189049
versus frozen V29, both seats, 12 workers and no telemetry. Advance only if all
six promotion criteria pass. Holdout 190000–190099 remains closed.

## Animals V23 — Validation result and Holdout preregistration

Full-capacity day 12 passes virgin Validation 189000–189049 at +$3,405.87
paired mean, +$3,467.43 trimmed mean, +$3,094.50 median, +$2,757.42 LCB95,
47/3 signs and 92% game win rate. Run the sole unchanged candidate once on
virgin Holdout 190000–190099 versus frozen V29, both seats, 12 workers and no
telemetry. Promote only if all six criteria pass; do not alter timing from the
Holdout.

## Animals V23 — Holdout result and Baseline V30 promotion

Full-capacity day 12 passes virgin Holdout 190000–190099 at +$3,041.20 paired
mean, +$3,044.26 trimmed mean, +$2,877.50 median, +$2,621.17 LCB95, 91/9
signs and 89.5% game win rate. Promote only `COW_FULL_CAPACITY_DAY = 12` over
frozen V29, keeping early capacity 8, mature capacity 16 and every other policy
fixed. Preserve V29, regenerate `submission.py` and freeze
`baselines/baseline_v30.py`; both are byte-identical at SHA-256
`51F93870C5AFB149D6FB9B4BF89E4B590ACE39A18C4A5F2168ABB3E2B3936C24`.

All 39 tests pass and modular versus frozen V30 is exact on reused Holdout
seeds 190000–190001.

## Workers V11 — V30-aware late-floor onset preregistration

**HYPOTHESIS.** V30 advances the mature Cow-capacity shock from day 15 to day
12 but still waits until day 15 to force its eighth worker. Starting the fixed
floor 8 nearer the new Cow shock may reduce task congestion and compound Milk
production earlier. The older Workers V9 rejection predates this interaction
and does not settle it.

**INTERVENTION.** Keep every V30 setting fixed and vary only
`ANIMAL_PHASE_HIRE_MIN_DAY = 10,11,12,13,14,15` on virgin TRAIN12
191000–191011 versus frozen V30, both seats, 12 benchmark workers and no full
telemetry. Day 15 must reproduce V30 exactly. The floor remains 8 and the end
day remains 27.

**FALSIFICATION/SELECTION.** A changed start day advances only with positive
paired mean, trimmed mean and median and more positive than negative seeds;
LCB95 > 0 is strong. If boundary day 10 wins robustly, extend lower on the same
TRAIN12 before selection. Advance at most two resolved candidates to TRAIN25
191000–191024. Validation 192000–192049 and Holdout 193000–193099 remain
closed.

## Workers V11 — TRAIN12 result and TRAIN25 preregistration

Start day 13 is the only resolved interior candidate worth confirming:
+$560.54 paired mean, +$694.30 trimmed mean, +$1,085.25 median, -$344.48
LCB95 and 9/3 signs. Days 10 and 11 are identical at +$531.54; day 14 is only
+$32.50; day 12 is a sharp collapse at -$4,521.83, showing that forcing the
eighth worker on the Cow-capacity day itself is harmful. Day 15 reproduces V30
exactly. Lock day 13's TRAIN12 CSV at SHA-256
`B2E64B7A6BB2DA27A3CCD9681924008A41807CD195DDCA7539E49CF1502FBFC1`.
Reuse 191000–191011 and execute only 191012–191024. Advance only if paired
mean, trimmed mean and median remain positive and positive seeds exceed
negative; LCB95 > 0 is strong. Validation and Holdout remain closed.

## Workers V11 — TRAIN25 result and Validation preregistration

Start day 13 confirms on TRAIN25 191000–191024 at +$701.46 paired mean,
+$771.87 trimmed mean, +$1,262 median, +$126.55 LCB95 and 19/6 signs. Lock
the combined CSV at SHA-256
`2E1C34437A2DECF56469DB3056966F03E23199F841463863E2C5C781FEA7E1C8`.
Run this sole unchanged candidate once on virgin Validation 192000–192049
versus frozen V30, both seats, 12 workers and no telemetry. Advance only if
LCB95, paired mean, trimmed mean and median are positive, positive seeds exceed
negative, and game win rate exceeds 50%. Holdout remains closed.

## Workers V11 — Validation result and Holdout preregistration

Start day 13 passes virgin Validation 192000–192049 at +$637.76 paired mean,
+$601.55 trimmed mean, +$1,356.50 median, +$150.49 LCB95, 36/14 signs and
69% game win rate. Run the sole unchanged candidate once on virgin Holdout
193000–193099 versus frozen V30, both seats, 12 workers and no telemetry.
Promote only if all six criteria pass; do not alter the timing from Holdout.

## Workers V11 — Holdout failure and rejection

Start day 13 remains positive on virgin Holdout 193000–193099 at +$269.83
paired mean, +$227.38 trimmed mean, +$746.50 median and 63/37 signs, but its
LCB95 is -$124.09. It therefore fails the preregistered primary criterion and
is rejected without promotion or timing rescue. Baseline V30 remains champion.

## Workers V12 — staged Cow-shock floor preregistration

**HYPOTHESIS.** V30 exposes capacity for 16 Cows on day 12 while still having
about three workers until day 15. Workers V11 shows that jumping straight to
floor 8 on day 12 is catastrophic, but does not test a smaller temporary bridge
before the proven late floor 8 begins.

**INTERVENTION.** Add only `COW_SHOCK_HIRE_FLOOR`, active from
`COW_FULL_CAPACITY_DAY` through the day before `ANIMAL_PHASE_HIRE_MIN_DAY`.
Floor 1 is an exact no-op control and reproduces V30; this is verified on reused
seeds 190000–190001. Test floors 1,4,5,6,7,8 on virgin TRAIN12
194000–194011 versus frozen V30, both seats and 12 workers. The promoted floor
8 on days 15–27 and every other V30 policy stay fixed.

**FALSIFICATION/SELECTION.** A changed floor advances only with positive paired
mean, trimmed mean and median and more positive than negative seeds; LCB95 > 0
is strong. Resolve immediate neighbors around a promising maximum and extend
only if floor 8 wins robustly. Advance at most two candidates to TRAIN25
194000–194024. Validation 195000–195049 and Holdout 196000–196099 remain
closed.

## Market V13 — TRAIN25 result and Validation preregistration

Intervals 12 and 13 confirm strongly on TRAIN25 at +$945.56 and +$915.22
paired mean, with LCB95 +$568.58 and +$523.95. Their direct difference is
+$30.34 with CI95 [-$29.85,+$90.53], so apply the preregistered tiebreak and
select only interval 12. Lock its CSV at SHA-256
`489581EE4EC7F201E313280769C76DC7DE07088317BA135D3DF6ECEAAEA677A4`.
Run the sole unchanged interval 12 once on virgin Validation 201000–201049
versus frozen V30. Advance only if all six promotion criteria pass. Holdout
202000–202099 remains closed.

## Market V13 — Validation result and Holdout preregistration

Interval 12 passes virgin Validation 201000–201049 at +$1,279.64 paired mean,
+$1,200.53 trimmed mean, +$785.50 median, +$919.89 LCB95, 49/1 signs and 92%
game win rate. Run the sole unchanged candidate once on virgin Holdout
202000–202099 versus frozen V30, both seats, 12 workers and no telemetry.
Promote only if all six criteria pass; do not alter cadence from Holdout.

## Market V13 — Holdout result and Baseline V31 promotion

Interval 12 passes virgin Holdout 202000–202099 at +$1,130.44 paired mean,
+$1,136.77 trimmed mean, +$902.25 median, +$899.13 LCB95, 85/15 signs and
88% game win rate. Promote only
`ANIMAL_FEED_PURCHASE_INTERVAL_HOURS = 12` over frozen V30, keeping buffer 2,
phase 0 and every other policy fixed. Preserve V30, regenerate `submission.py`
and freeze `baselines/baseline_v31.py`; both are byte-identical at SHA-256
`4DC04D9B6C8CB6E027ADEA228B7BCE8547E15C871B64E76A7D85F9DDA2A5863A`.

All 39 tests pass and modular versus frozen V31 is exact on reused Holdout
seeds 202000–202001.

## V31 radiography and Market V14 preregistration

An exact-control replay on already-open Holdout seeds 202000–202001 confirms
V31 and records 18 mean BUY_PRODUCT orders, $6,468 product spend, 187.5 FEED,
204.5 Milk, 205 Fertilizer, 1,890.5 MOVE and 861.75 PASS actions per agent-side.
The cadence changed from 6 to 12 hours but inherited phase 0; the set of market
hours is therefore new and the old six-hour phase result is not transportable.

Keep every V31 policy fixed and vary only
`ANIMAL_FEED_PURCHASE_HOUR_OFFSET = 0..11` on virgin TRAIN12
203000–203011 versus frozen V31, both seats, 12 workers and no telemetry.
Offset 0 must reproduce V31 exactly. A changed phase advances only with
positive paired mean, trimmed mean and median and more positive than negative
seeds; LCB95 > 0 is strong. Advance at most two resolved candidates to TRAIN25
203000–203024. Validation 204000–204049 and Holdout 205000–205099 remain
closed.
