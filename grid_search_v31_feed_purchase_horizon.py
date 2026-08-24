"""Market V15: recalibrate feed-purchase horizon for V31's 12-hour cadence."""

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


BASELINE_V31_SHA256 = (
    "4DC04D9B6C8CB6E027ADEA228B7BCE8547E15C871B64E76A7D85F9DDA2A5863A"
)
HORIZONS = (0, 3, 4, 5, 6, 7, 8, 9, 10, 12)
CONTROL = 7


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=206000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--horizons", type=int, nargs="+", default=HORIZONS)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v15_v31_feed_purchase_horizon_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.horizons or any(value < 0 for value in args.horizons):
        raise ValueError("Grid must contain exact V31 control horizon 7")
    if sha256(Path("baselines/baseline_v31.py")) != BASELINE_V31_SHA256:
        raise RuntimeError("Frozen Baseline V31 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for horizon in args.horizons:
        path = args.output_dir / f"horizon_{horizon}.csv"
        rows = (
            load_reusable_rows(path, args.seed_start, args.seeds)
            if path.is_file() else None
        )
        if rows is None:
            started = time.perf_counter()
            benchmark(
                agent_a=agent, agent_b="baseline_v31", num_seeds=args.seeds,
                csv_filename=path, workers=args.workers,
                seed_start=args.seed_start,
                animal_feed_purchase_interval_hours=12,
                animal_feed_purchase_hour_offset=0,
                animal_feed_purchase_min_days_left=horizon,
            )
            rows = load_reusable_rows(path, args.seed_start, args.seeds)
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"
        result = summarize(float(horizon), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["animal_feed_purchase_min_days_left"] = horizon
        result["passed_train_filter"] = (
            horizon != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if horizon == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Feed horizon 7 failed exact V31 control")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Market V15 V31 feed-purchase horizon",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed horizon needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is strong."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for row in results:
        print(
            f"horizon={row['animal_feed_purchase_min_days_left']:>2}: "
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
