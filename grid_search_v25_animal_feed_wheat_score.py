"""Crops V1: vary Wheat crop score only while animals exist in V25."""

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


BASELINE_V25_SHA256 = (
    "38EC8A69D004940ABB1F9EB698199E6B42B5F0AB5CC9C0655E61A2996A6F452F"
)
WEIGHTS = (1.0, 1.25, 1.5, 2.0, 3.0, 4.0, 6.0)
CONTROL = 1.0


def label(value):
    return f"{value:.2f}".replace(".", "p")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=161000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--weights", type=float, nargs="+", default=WEIGHTS)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/crops_v1_v25_animal_feed_wheat_score_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.weights or any(value <= 0 for value in args.weights):
        raise ValueError("Grid must contain exact V25 control weight 1.0")
    if sha256(Path("baselines/baseline_v25.py")) != BASELINE_V25_SHA256:
        raise RuntimeError("Frozen Baseline V25 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for weight in args.weights:
        path = args.output_dir / f"weight_{label(weight)}.csv"
        rows = (
            load_reusable_rows(path, args.seed_start, args.seeds)
            if path.is_file() else None
        )
        if rows is None:
            started = time.perf_counter()
            benchmark(
                agent_a=agent, agent_b="baseline_v25", num_seeds=args.seeds,
                csv_filename=path, workers=args.workers,
                seed_start=args.seed_start,
                animal_feed_wheat_score_weight=weight,
                animal_feed_wheat_buffer=2,
                animal_feed_purchase_interval_hours=6,
                animal_feed_purchase_hour_offset=0,
                animal_feed_purchase_min_days_left=5,
                sell_interval_hours=1, sell_min_shed_total=10,
                sell_max_units_per_item=50, task_distance_penalty=50,
                enable_fertilizer_application=False,
            )
            rows = load_reusable_rows(path, args.seed_start, args.seeds)
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(weight, rows, elapsed, source=source)
        result.pop("time_exponent")
        result["animal_feed_wheat_score_weight"] = weight
        result["passed_train_filter"] = (
            weight != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if weight == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Feed-Wheat score weight 1 failed exact V25 control")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Crops V1 V25 animal-feed Wheat score",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed weight needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is strong; "
                "extend if boundary 6 wins robustly."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for row in results:
        print(
            f"weight={row['animal_feed_wheat_score_weight']:.2f}: "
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
