"""Land V4: confirm productive thresholds 24, 25 and 26 on TRAIN25."""

import argparse
import math
import statistics
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_first_expansion_productive import (
    aggregate_diagnostics,
    load_rows,
    write_csv,
)
from grid_search_late_cows import paired_by_seed
from grid_search_time_exponent import summarize


THRESHOLDS = (24, 25, 26)
TRAIN_START = 44000
LOCKED_SEEDS = 12
TOTAL_SEEDS = 25


def direct(left, right):
    values_left = paired_by_seed(left)
    values_right = paired_by_seed(right)
    values = [values_left[seed] - values_right[seed] for seed in sorted(values_left)]
    value_mean = statistics.fmean(values)
    half = 1.96 * statistics.stdev(values) / math.sqrt(len(values))
    return {
        "comparison": "-".join((str(int(values_left is not None)), str(int(values_right is not None)))),
        "mean": value_mean,
        "median": statistics.median(values),
        "ci95_low": value_mean - half,
        "ci95_high": value_mean + half,
        "left_wins": sum(value > 0 for value in values),
        "ties": sum(value == 0 for value in values),
        "right_wins": sum(value < 0 for value in values),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--source-dir", type=Path,
        default=Path("benchmarks/land_v4_v9_productive_threshold_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/land_v4_v9_productive_threshold_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    combined = {}
    ranking = []
    for threshold in THRESHOLDS:
        locked = load_rows(
            args.source_dir / f"threshold_{threshold:02d}.csv",
            TRAIN_START,
            LOCKED_SEEDS,
        )
        if locked is None:
            raise RuntimeError(f"Missing locked TRAIN12 threshold {threshold}")
        missing_path = args.output_dir / f"threshold_{threshold}_seeds_44012_44024.csv"
        missing = load_rows(
            missing_path,
            TRAIN_START + LOCKED_SEEDS,
            TOTAL_SEEDS - LOCKED_SEEDS,
        )
        if missing is None:
            missing = benchmark(
                agent_a=agent,
                agent_b="baseline_v9",
                num_seeds=TOTAL_SEEDS - LOCKED_SEEDS,
                csv_filename=missing_path,
                workers=args.workers,
                seed_start=TRAIN_START + LOCKED_SEEDS,
                first_expansion_min_productive_tiles=threshold,
                collect_land_diagnostics=True,
            )
        rows = sorted([*locked, *missing], key=lambda row: (int(row["seed"]), int(row["seat_a"])))
        combined[threshold] = rows
        write_csv(args.output_dir / f"threshold_{threshold}.csv", rows)
        result = summarize(2.10, rows, 0, source="locked+executed")
        result.pop("time_exponent")
        ranking.append({**result, **aggregate_diagnostics(threshold, rows)})

    ranking.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", ranking)
    comparisons = []
    for left, right in ((26, 25), (26, 24), (25, 24)):
        result = direct(combined[left], combined[right])
        result["comparison"] = f"{left}-{right}"
        comparisons.append(result)
    write_csv(args.output_dir / "direct_comparisons.csv", comparisons)

    for row in ranking:
        print(
            f"T={row['first_expansion_min_productive_tiles']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, expand={row['first_expansion_rate']:.1%}"
        )
    for row in comparisons:
        print(
            f"D({row['comparison']}): mean=${row['mean']:+,.2f}, "
            f"median=${row['median']:+,.2f}, CI95="
            f"[${row['ci95_low']:+,.2f}, ${row['ci95_high']:+,.2f}], "
            f"wins/ties/losses={row['left_wins']}/{row['ties']}/{row['right_wins']}"
        )


if __name__ == "__main__":
    main()
