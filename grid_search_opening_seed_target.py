"""Opening V3: decouple early seed inventory target from the V16 value."""

import argparse
import json
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_early_hire_floor import load_rows, write_csv
from grid_search_late_cows import paired_by_seed
from grid_search_time_exponent import summarize


TARGETS = (1, 2, 3, 4, 6, 8, 12, 16, 24)
SNAPSHOT_DAYS = (0, 1, 3, 5)


def mean(values):
    return statistics.mean(values) if values else 0.0


def diagnostics(rows):
    snapshots = {day: [] for day in SNAPSHOT_DAYS}
    for row in rows:
        diagnostic = row["_worker_diagnostics"]
        by_day = {item["day"]: item for item in diagnostic["days"]}
        for day in SNAPSHOT_DAYS:
            snapshots[day].append(by_day[day])
    result = {}
    for day, values in snapshots.items():
        for field in (
            "cash", "seed_spend", "productive_tiles", "planted_wheat",
            "planted_carrot", "planted_melon", "actions_move",
            "actions_plant", "actions_water", "worker_days",
        ):
            result[f"{field}_day_{day}_mean"] = mean(
                [float(item[field]) for item in values]
            )
    result["day0_cash_le_250_rate"] = mean([
        float(item["cash"] <= 250) for item in snapshots[0]
    ])
    result["day1_cash_le_250_rate"] = mean([
        float(item["cash"] <= 250) for item in snapshots[1]
    ])
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=98000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--targets", type=int, nargs="+", default=TARGETS)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/opening_v3_seed_target_train12"),
    )
    args = parser.parse_args()
    if 3 not in args.targets or any(target < 1 for target in args.targets):
        raise ValueError("Grid must include exact V16 control target 3")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for target in args.targets:
        path = args.output_dir / f"target_{target}.csv"
        rows = load_rows(path, args.seed_start, args.seeds)
        if rows is None:
            started = time.perf_counter()
            rows = benchmark(
                agent_a=agent, agent_b="baseline_v16", num_seeds=args.seeds,
                csv_filename=path, workers=args.workers,
                seed_start=args.seed_start,
                opening_seed_target_per_worker=target,
                collect_worker_diagnostics=True, worker_diagnostics_max_day=5,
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

        result = summarize(float(target), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["opening_seed_target_per_worker"] = target
        result.update(diagnostics(rows))
        result["passed_train_filter"] = (
            target != 3
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if target == 3 and any(paired_by_seed(rows).values()):
            raise RuntimeError("Seed target 3 failed exact V16 reproduction")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Opening V3 seed target per worker days 0-3",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": 3,
            "near_all_in_target": 24,
            "rule": (
                "Changed target must have positive paired mean, trimmed mean "
                "and median with positive signs exceeding negative. LCB95>0 "
                "is strong. Extend above 24 only if target 24 wins robustly "
                "and the purchased inventory is executable."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8"
    )
    for row in results:
        print(
            f"target={row['opening_seed_target_per_worker']:>2}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, cash d0/d1="
            f"${row['cash_day_0_mean']:,.0f}/${row['cash_day_1_mean']:,.0f}, "
            f"tiles d0/d1={row['productive_tiles_day_0_mean']:.1f}/"
            f"{row['productive_tiles_day_1_mean']:.1f}, "
            f"passed={row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
