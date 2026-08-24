# RESEARCH STATE

## Current Champion
baseline_v32.py
SHA256: D2D6324515BD1C0584CDD9AE2E399D647258B89A7D669268267BC7E229563AC5

## Baseline V32 Settings
| Parameter | Value |
| --- | --- |
| SHED_ADJACENT | [(4, 4), (5, 4), (4, 5), (5, 5)] |
| CROP_DATA | { |
| ANIMAL_DATA | { |
| LAND_PRICES | [1000, 2000, 4000] |
| TIME_EXPONENT | 2.10 |
| MELON_SCORE_WEIGHT | 1.0 |
| ANIMAL_FEED_WHEAT_SCORE_WEIGHT | 1.60 |
| SCORE_DIAGNOSTIC | None |
| FIRST_EXPANSION_MIN_DAY | 0 |
| FIRST_EXPANSION_MIN_PRODUCTIVE_TILES | 26 |
| EARLY_HIRE_FLOOR | 1 |
| MELON_PHASE_HIRE_FLOOR | 7 |
| ANIMAL_PHASE_HIRE_FLOOR | 8 |
| ANIMAL_PHASE_HIRE_MIN_DAY | 15 |
| ANIMAL_PHASE_HIRE_MAX_DAY | 27 |
| COW_SHOCK_HIRE_FLOOR | 1 |
| ENABLE_GOOSE_BRANCH | False |
| ENABLE_THIRD_QUADRANT | False |
| ENABLE_FERTILIZER_APPLICATION | False |
| ENABLE_FERTILIZER_COLLECTION | True |
| PREFER_NEAR_SHED_PASTURES | False |
| EARLY_PASTURE_RESERVED_TILES | 0 |
| MAX_COWS | 16 |
| EARLY_COW_CAPACITY | 8 |
| COW_FULL_CAPACITY_DAY | 12 |
| MAX_SHEEP | 0 |
| COW_BRANCH_MIN_DAY | 6 |
| COW_MIN_DAYS_LEFT_TO_BUY | 9 |
| ANIMAL_FEED_WHEAT_BUFFER | 2 |
| ANIMAL_FEED_PURCHASE_INTERVAL_HOURS | 12 |
| ANIMAL_FEED_PURCHASE_HOUR_OFFSET | 0 |
| ANIMAL_FEED_PURCHASE_MIN_DAYS_LEFT | 7 |
| ANIMAL_WHEAT_SELL_RESERVE_PER_ANIMAL | 2 |
| FORCED_WHEAT_PURCHASE_LAST_DAY | -1 |
| OPENING_SEED_TARGET_PER_WORKER | 3 |
| TASK_DISTANCE_PENALTY | 50 |
| TASK_ON_TARGET_BONUS | 150 |
| GLOBAL_GREEDY_ASSIGNMENT | True |
| OPTIMAL_GLOBAL_ASSIGNMENT | False |
| REOPTIMIZE_SELECTED_TASK_WORKERS | False |
| PLANNED_SALE_BUDGET_FRACTION | 0.0 |
| SELL_INTERVAL_HOURS | 1 |
| SELL_MIN_SHED_TOTAL | 10 |
| SELL_MAX_UNITS_PER_ITEM | 50 |
| FERTILIZER_SELL_RESERVE | 0 |
| P_FEED_CRIT | 1200   # Animal about to escape |
| P_WATER_CRIT | 1100   # Plant about to die |
| P_FEED | 900    # Normal animal feed |
| P_WATER | 850    # Normal watering |
| P_HARVEST_FULL | 800    # Mature crop or full animal storage |
| P_CARE | 700    # Animal care |
| P_HARVEST | 650    # Available yield |
| P_COLLECT_FERT | 500    # Animal fertilizer |
| P_PLACE | 480    # Place animal from inventory onto structure |
| P_PICKUP_GOOSE | 470    # Pick up goose from shed to place |
| P_BUILD_COOP | 420    # Build new coop |
| P_COW_ENTRY | 1050   # Complete paid Cow logistics before routine crop work |
| P_FERTILIZE | 380    # Fertilize crop |
| P_PLANT | 300    # Plant seed |
| P_DIG | 100    # Remove weed |
| P_PICKUP_WHEAT | 600    # Pick up wheat for feeding (high if animals unfed) |
| P_DROP | 200    # Drop items at shed |

## Parked Experiments
- Animals V30: Parked after TRAIN12, candidate P_ANIMAL_HARVEST = 800.

## Highest-EV Structural Hypotheses
1. Modern Land: Buy second quadrant (~day 6-8)
2. Modern Land: Buy third quadrant (~day 10-11)
3. Opening Liquidity: Deliberate small amount of short crops (Wheat) to fund land/animals
4. Early Workers Revisit: Opening hire floor
5. Mixed Cow + Sheep composition
6. Strawberry / Crop Portfolio
