"""Market V6: recalibrate V23's feed-Wheat purchase cadence."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import sha256
from grid_search_first_expansion_productive import write_csv
from grid_search_late_cows import paired_by_seed
from grid_search_time_exponent import load_reusable_rows, summarize


BASELINE_V23_SHA256 = (
    "FB1BC1FCBC90269AB9E0F63DAD1A44B1CF7693637C84E6D28B86AE528981B4A0"
)
INTERVALS = (1, 2, 3, 4, 6, 8, 12, 24)
CONTROL = 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=149000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--intervals", type=int, nargs="+", default=INTERVALS)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v6_v23_feed_purchase_interval_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.intervals or any(value < 1 for value in args.intervals):
        raise ValueError("Grid must contain exact V23 control 1 and positive values")
    if sha256(Path("baselines/baseline_v23.py")) != BASELINE_V23_SHA256:
        raise RuntimeError("Frozen Baseline V23 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for interval in args.intervals:
        path = args.output_dir / f"interval_{interval}.csv"
        rows = (
            load_reusable_rows(path, args.seed_start, args.seeds)
            if path.is_file() else None
        )
        if rows is None:
            started = time.perf_counter()
            benchmark(
                agent_a=agent,
                agent_b="baseline_v23",
                num_seeds=args.seeds,
                csv_filename=path,
                workers=args.workers,
                seed_start=args.seed_start,
                animal_feed_purchase_interval_hours=interval,
                sell_interval_hours=1,
                sell_min_shed_total=10,
                sell_max_units_per_item=50,
                task_distance_penalty=50,
                enable_fertilizer_application=False,
            )
            rows = load_reusable_rows(path, args.seed_start, args.seeds)
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(float(interval), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["animal_feed_purchase_interval_hours"] = interval
        result["passed_train_filter"] = (
            interval != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if interval == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Feed purchase interval 1 failed exact V23 control")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Market V6 V23 feed-Wheat purchase cadence",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed value needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. One and 24 are natural cadence bounds."
            ),
            "ranking": results,
        }, indent=2) + "\n",
        encoding="utf-8",
    )
    for row in results:
        print(
            f"interval={row['animal_feed_purchase_interval_hours']:>2}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, WR={row['win_rate']:.2%}, "
            f"passed={row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
