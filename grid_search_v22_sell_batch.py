"""Market V5: recalibrate V22's per-product periodic sale batch."""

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
BATCHES = (1, 2, 3, 5, 8, 10, 15, 20, 30)
CONTROL = 15


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=146000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--batches", type=int, nargs="+", default=BATCHES)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v5_v22_sell_batch_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.batches or any(value < 1 for value in args.batches):
        raise ValueError("Grid must contain exact V22 control 15 and positive values")
    if sha256(Path("baselines/baseline_v22.py")) != BASELINE_V22_SHA256:
        raise RuntimeError("Frozen Baseline V22 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for batch in args.batches:
        path = args.output_dir / f"batch_{batch}.csv"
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
                sell_min_shed_total=10,
                sell_max_units_per_item=batch,
                task_distance_penalty=50,
                enable_fertilizer_application=False,
            )
            rows = load_reusable_rows(path, args.seed_start, args.seeds)
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(float(batch), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["sell_max_units_per_item"] = batch
        result["passed_train_filter"] = (
            batch != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if batch == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Sale batch 15 failed exact V22 control")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Market V5 V22 per-product sale batch",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed value needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Extend only if upper batch 30 wins robustly; 1 is "
                "the natural lower boundary."
            ),
            "ranking": results,
        }, indent=2) + "\n",
        encoding="utf-8",
    )
    for row in results:
        print(
            f"batch={row['sell_max_units_per_item']:>2}: "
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
