"""Land V4: re-optimize the first expansion after V9 workforce promotions."""

import argparse
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_first_expansion_productive import (
    aggregate_diagnostics,
    load_rows,
    print_ranking,
    write_csv,
)
from grid_search_time_exponent import summarize


THRESHOLDS = (0, 8, 12, 14, 16, 18, 20, 22, 24, 26)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=44000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--thresholds", type=int, nargs="+", default=THRESHOLDS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/land_v4_v9_productive_threshold_train12"),
    )
    args = parser.parse_args()
    if 0 not in args.thresholds or any(value < 0 for value in args.thresholds):
        raise ValueError("Grid must include exact V9 control threshold zero")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for threshold in args.thresholds:
        csv_path = args.output_dir / f"threshold_{threshold:02d}.csv"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        if rows is None:
            started = time.perf_counter()
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v9",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                workers=args.workers,
                seed_start=args.seed_start,
                first_expansion_min_productive_tiles=threshold,
                collect_land_diagnostics=True,
            )
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(2.10, rows, elapsed, source=source)
        result.pop("time_exponent")
        results.append({**result, **aggregate_diagnostics(threshold, rows)})

    control = next(row for row in results if row["first_expansion_min_productive_tiles"] == 0)
    if any((control[field] != 0 for field in ("paired_margin_mean", "paired_margin_median", "positive_seeds", "negative_seeds"))):
        raise RuntimeError("Threshold zero failed exact V9 reproduction")

    results.sort(
        key=lambda row: (
            row["paired_margin_mean"],
            row["paired_trimmed_mean"],
            row["paired_margin_median"],
            row["lcb95"],
        ),
        reverse=True,
    )
    write_csv(args.output_dir / "ranking.csv", results)
    print_ranking(results)


if __name__ == "__main__":
    main()
