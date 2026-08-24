"""Animals V21: recalibrate mature Cow capacity after the V29 worker promotion."""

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


BASELINE_V29_SHA256 = (
    "D6BFD907FE68DC5E12567D3422C38D954EC3CAD8F7D1A403C756CD8965560F43"
)
CAPACITIES = (14, 15, 16, 17, 18, 20)
CONTROL = 16


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=179000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--capacities", type=int, nargs="+", default=CAPACITIES)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v21_v29_cow_capacity_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.capacities or any(value < 0 for value in args.capacities):
        raise ValueError("Grid must contain exact V29 Cow-capacity control 16")
    if sha256(Path("baselines/baseline_v29.py")) != BASELINE_V29_SHA256:
        raise RuntimeError("Frozen Baseline V29 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for capacity in args.capacities:
        path = args.output_dir / f"max_cows_{capacity}.csv"
        rows = (
            load_reusable_rows(path, args.seed_start, args.seeds)
            if path.is_file() else None
        )
        if rows is None:
            started = time.perf_counter()
            benchmark(
                agent_a=agent, agent_b="baseline_v29", num_seeds=args.seeds,
                csv_filename=path, workers=args.workers,
                seed_start=args.seed_start, max_cows=capacity,
            )
            rows = load_reusable_rows(path, args.seed_start, args.seeds)
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"
        result = summarize(float(capacity), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["max_cows"] = capacity
        result["passed_train_filter"] = (
            capacity != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if capacity == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("MAX_COWS=16 failed exact V29 control")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Animals V21 V29-aware mature Cow capacity",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed capacity needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Fill missing immediate neighbors around a promising "
                "maximum before selecting at most two candidates for TRAIN25."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for row in results:
        print(
            f"cows={row['max_cows']}: mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, WR={row['win_rate']:.2%}, "
            f"passed={row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
