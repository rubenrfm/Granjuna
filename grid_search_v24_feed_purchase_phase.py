"""Market V7: vary only V24's six-hour feed-purchase phase."""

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


BASELINE_V24_SHA256 = (
    "B9CCB7CA3617FB5F7925E00C28F904FA39EB018CD13482F5B9C0D0982C0DCEDD"
)
PHASES = (0, 1, 2, 3, 4, 5)
CONTROL = 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=152000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--phases", type=int, nargs="+", default=PHASES)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v7_v24_feed_purchase_phase_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.phases or any(not 0 <= value < 6 for value in args.phases):
        raise ValueError("Grid must contain exact V24 control 0 and phases 0..5")
    if sha256(Path("baselines/baseline_v24.py")) != BASELINE_V24_SHA256:
        raise RuntimeError("Frozen Baseline V24 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for phase in args.phases:
        path = args.output_dir / f"phase_{phase}.csv"
        rows = (
            load_reusable_rows(path, args.seed_start, args.seeds)
            if path.is_file() else None
        )
        if rows is None:
            started = time.perf_counter()
            benchmark(
                agent_a=agent, agent_b="baseline_v24", num_seeds=args.seeds,
                csv_filename=path, workers=args.workers,
                seed_start=args.seed_start,
                animal_feed_purchase_interval_hours=6,
                animal_feed_purchase_hour_offset=phase,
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

        result = summarize(float(phase), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["animal_feed_purchase_hour_offset"] = phase
        result["passed_train_filter"] = (
            phase != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if phase == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Feed purchase phase 0 failed exact V24 control")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Market V7 V24 six-hour feed-purchase phase",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed phase needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is strong."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for row in results:
        print(
            f"phase={row['animal_feed_purchase_hour_offset']}: "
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
