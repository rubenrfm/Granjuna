"""Opening V2: early-worker capacity after V16 crop-allocation promotion."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_early_hire_floor import (
    add_control_deltas,
    aggregate_daily,
    daily_rows,
    diagnostic_summary,
    load_rows,
    print_ranking,
    write_csv,
)
from grid_search_late_cows import paired_by_seed
from grid_search_time_exponent import summarize


FLOORS = tuple(range(1, 9))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=95000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--floors", type=int, nargs="+", default=FLOORS)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/opening_v2_early_hire_floor_train12"),
    )
    args = parser.parse_args()
    if 1 not in args.floors or any(floor < 1 for floor in args.floors):
        raise ValueError("Grid must include exact V16 control floor 1")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    all_daily_rows = []
    all_daily_summaries = []
    for floor in args.floors:
        path = args.output_dir / f"floor_{floor}.csv"
        rows = load_rows(path, args.seed_start, args.seeds)
        if rows is None:
            started = time.perf_counter()
            rows = benchmark(
                agent_a=agent, agent_b="baseline_v16", num_seeds=args.seeds,
                csv_filename=path, workers=args.workers,
                seed_start=args.seed_start, early_hire_floor=floor,
                collect_worker_diagnostics=True, worker_diagnostics_max_day=8,
            )
            elapsed = time.perf_counter() - started
            source = "executed"
            for row in rows:
                row["_worker_diagnostics"] = json.loads(
                    row["early_worker_diagnostics_json"]
                )
        else:
            elapsed = 0.0
            source = "reused"

        per_game = daily_rows(floor, rows)
        all_daily_rows.extend(per_game)
        all_daily_summaries.extend(aggregate_daily(floor, per_game))
        result = summarize(float(floor), rows, elapsed, source=source)
        result.pop("time_exponent")
        result.update(diagnostic_summary(floor, rows))
        result["passed_train_filter"] = (
            floor != 1
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if floor == 1 and any(paired_by_seed(rows).values()):
            raise RuntimeError("EARLY_HIRE_FLOOR=1 failed exact V16 reproduction")

    add_control_deltas(results)
    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    write_csv(args.output_dir / "daily_diagnostics.csv", all_daily_rows)
    write_csv(args.output_dir / "daily_summary.csv", all_daily_summaries)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Opening V2 modern early-worker capacity",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": 1,
            "rule": (
                "Changed floor must have positive paired mean, trimmed mean "
                "and median with positive signs exceeding negative. LCB95>0 "
                "is strong. Extend upward if boundary 8 wins robustly."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8"
    )
    print_ranking(results)


if __name__ == "__main__":
    main()
