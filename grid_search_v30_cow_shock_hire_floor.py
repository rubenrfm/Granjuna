"""Workers V12: staged worker bridge around V30's Cow-capacity shock."""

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


BASELINE_V30_SHA256 = (
    "51F93870C5AFB149D6FB9B4BF89E4B590ACE39A18C4A5F2168ABB3E2B3936C24"
)
FLOORS = (1, 4, 5, 6, 7, 8)
CONTROL = 1
DIAGNOSTIC_DAYS = (11, 12, 13, 14, 15, 16)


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
    parser.add_argument("--seed-start", type=int, default=194000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--floors", type=int, nargs="+", default=FLOORS)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/workers_v12_v30_cow_shock_floor_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.floors or any(floor < 1 for floor in args.floors):
        raise ValueError("Grid must contain exact V30 control floor 1")
    if sha256(Path("baselines/baseline_v30.py")) != BASELINE_V30_SHA256:
        raise RuntimeError("Frozen Baseline V30 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for floor in args.floors:
        path = args.output_dir / f"cow_shock_floor_{floor}.csv"
        rows = load_rows(path, args.seed_start, args.seeds)
        if rows is None:
            started = time.perf_counter()
            benchmark(
                agent_a=agent, agent_b="baseline_v30", num_seeds=args.seeds,
                csv_filename=path, workers=args.workers,
                seed_start=args.seed_start, cow_shock_hire_floor=floor,
                collect_worker_diagnostics=True,
                worker_diagnostics_max_day=16,
            )
            rows = load_rows(path, args.seed_start, args.seeds)
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(float(floor), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["cow_shock_hire_floor"] = floor
        result.update(daily_summary(rows))
        result["passed_train_filter"] = (
            floor != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if floor == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Cow-shock floor 1 failed exact V30 control")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Workers V12 V30 Cow-shock bridge floor",
            "train_seed_range": [
                args.seed_start, args.seed_start + args.seeds - 1,
            ],
            "control": CONTROL,
            "fixed_days": [12, 14],
            "fixed_late_floor": 8,
            "fixed_late_window": [15, 27],
            "rule": (
                "Changed value needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Resolve neighbors and extend only if floor 8 wins."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8"
    )
    for row in results:
        print(
            f"floor={row['cow_shock_hire_floor']:>2}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, workers d12="
            f"{row['day_12_workers_day_mean']:.2f}, d14="
            f"{row['day_14_workers_day_mean']:.2f}, passed="
            f"{row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
