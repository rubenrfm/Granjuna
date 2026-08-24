"""Workers V9: advance V21's seven-worker refill phase."""

import argparse
import json
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import sha256
from grid_search_early_hire_floor import load_rows, write_csv
from grid_search_late_cows import paired_by_seed
from grid_search_time_exponent import summarize


BASELINE_V21_SHA256 = (
    "36E52314FFBA2E2F297886C9948E839BB22B2948BC43852D63D9CA3419AE7707"
)
START_DAYS = (9, 10, 11, 12, 13, 14, 15)
CONTROL = 15
DIAGNOSTIC_DAYS = (9, 10, 11, 12, 13, 14, 15, 16)


def mean(values):
    return statistics.mean(values) if values else 0.0


def daily_summary(rows):
    result = {}
    for day in DIAGNOSTIC_DAYS:
        snapshots = [
            next(
                item for item in row["_worker_diagnostics"]["days"]
                if item["day"] == day
            )
            for row in rows
        ]
        for field in (
            "cash", "productive_tiles", "workers_day", "hires_day",
            "actions_move_day", "actions_dig_day", "actions_plant_day",
            "actions_water_day", "actions_harvest_day",
        ):
            result[f"day_{day}_{field}_mean"] = mean(
                [snapshot[field] for snapshot in snapshots]
            )
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=137000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--start-days", type=int, nargs="+", default=START_DAYS)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/workers_v9_v21_late_hire_start_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.start_days or any(day < 0 for day in args.start_days):
        raise ValueError("Grid must contain exact V21 control day 15")
    if sha256(Path("baselines/baseline_v21.py")) != BASELINE_V21_SHA256:
        raise RuntimeError("Frozen Baseline V21 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for start_day in args.start_days:
        path = args.output_dir / f"start_day_{start_day}.csv"
        rows = load_rows(path, args.seed_start, args.seeds)
        if rows is None:
            started = time.perf_counter()
            rows = benchmark(
                agent_a=agent, agent_b="baseline_v21", num_seeds=args.seeds,
                csv_filename=path, workers=args.workers,
                seed_start=args.seed_start, animal_phase_hire_floor=7,
                animal_phase_hire_min_day=start_day,
                animal_phase_hire_max_day=27,
                task_distance_penalty=50,
                enable_fertilizer_application=False,
                collect_worker_diagnostics=True,
                worker_diagnostics_max_day=16,
            )
            rows = load_rows(path, args.seed_start, args.seeds)
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(float(start_day), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["animal_phase_hire_min_day"] = start_day
        result.update(daily_summary(rows))
        result["passed_train_filter"] = (
            start_day != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if start_day == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Late-hire start day 15 failed exact V21 control")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Workers V9 V21 late-hire start",
            "train_seed_range": [
                args.seed_start, args.seed_start + args.seeds - 1,
            ],
            "control": CONTROL,
            "fixed_floor": 7,
            "fixed_end_day": 27,
            "rule": (
                "Changed value needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Extend only if a boundary wins robustly."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8"
    )
    for row in results:
        print(
            f"start={row['animal_phase_hire_min_day']:>2}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, productive d13="
            f"{row['day_13_productive_tiles_mean']:.1f}, d15="
            f"{row['day_15_productive_tiles_mean']:.1f}, passed="
            f"{row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
