"""Market V4: recalibrate V22's periodic-sale inventory threshold."""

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


BASELINE_V22_SHA256 = (
    "93013E969A497C7740A00989119061F7A94395A93DD41A332B1659E9B1057C93"
)
THRESHOLDS = (1, 3, 5, 8, 10, 15, 20, 30, 50)
CONTROL = 10


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=143000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--thresholds", type=int, nargs="+", default=THRESHOLDS)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v4_v22_sell_threshold_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.thresholds or any(value < 1 for value in args.thresholds):
        raise ValueError("Grid must contain exact V22 control 10 and positive values")
    if sha256(Path("baselines/baseline_v22.py")) != BASELINE_V22_SHA256:
        raise RuntimeError("Frozen Baseline V22 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for threshold in args.thresholds:
        path = args.output_dir / f"threshold_{threshold}.csv"
        rows = (
            load_reusable_rows(path, args.seed_start, args.seeds)
            if path.is_file() else None
        )
        if rows is None:
            started = time.perf_counter()
            benchmark(
                agent_a=agent,
                agent_b="baseline_v22",
                num_seeds=args.seeds,
                csv_filename=path,
                workers=args.workers,
                seed_start=args.seed_start,
                sell_interval_hours=1,
                sell_min_shed_total=threshold,
                task_distance_penalty=50,
                enable_fertilizer_application=False,
            )
            rows = load_reusable_rows(path, args.seed_start, args.seeds)
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(float(threshold), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["sell_min_shed_total"] = threshold
        result["passed_train_filter"] = (
            threshold != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if threshold == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Sale threshold 10 failed exact V22 control")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Market V4 V22 periodic-sale threshold",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed value needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Extend only if an upper boundary wins robustly; 1 is "
                "the natural lower boundary."
            ),
            "ranking": results,
        }, indent=2) + "\n",
        encoding="utf-8",
    )
    for row in results:
        print(
            f"threshold={row['sell_min_shed_total']:>2}: "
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
