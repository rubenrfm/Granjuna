"""Worker V1 TRAIN12 grid against frozen Baseline V4."""

import argparse
import csv
import json
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import WORKER_DIAGNOSTIC_FIELDS, benchmark
from grid_search_time_exponent import summarize


FLOORS = (1, 2, 3, 4, 5, 6)
SNAPSHOT_DAYS = (1, 2, 3, 5, 8)
ACTION_TYPES = ("move", "dig", "plant", "water", "harvest")


def mean(values):
    return statistics.mean(values) if values else 0.0


def load_rows(path, seed_start, num_seeds):
    if not path.is_file():
        return None
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    expected_seeds = set(range(seed_start, seed_start + num_seeds))
    try:
        actual_seeds = {int(row["seed"]) for row in rows}
    except (KeyError, TypeError, ValueError):
        return None
    if len(rows) != num_seeds * 2 or actual_seeds != expected_seeds:
        return None
    if not set(WORKER_DIAGNOSTIC_FIELDS).issubset(rows[0]):
        return None
    for row in rows:
        row["seed"] = int(row["seed"])
        row["seat_a"] = int(row["seat_a"])
        for field in ("reward_a", "reward_b", "margin"):
            row[field] = float(row[field])
        row["_worker_diagnostics"] = json.loads(
            row["early_worker_diagnostics_json"]
        )
    return rows


def daily_rows(floor, rows):
    result = []
    for row in rows:
        diagnostic = row["_worker_diagnostics"]
        for day in diagnostic["days"]:
            result.append(
                {
                    "early_hire_floor": floor,
                    "seed": row["seed"],
                    "seat_a": row["seat_a"],
                    "first_melon_planting_day": diagnostic[
                        "first_melon_planting_day"
                    ],
                    "max_money_replay_error": diagnostic[
                        "max_money_replay_error"
                    ],
                    **day,
                }
            )
    return result


def aggregate_daily(floor, rows):
    grouped = {}
    for row in rows:
        grouped.setdefault(row["day"], []).append(row)
    summaries = []
    identity = {
        "early_hire_floor",
        "seed",
        "seat_a",
        "day",
        "first_melon_planting_day",
        "max_money_replay_error",
    }
    metric_fields = [field for field in rows[0] if field not in identity]
    for day, day_rows in sorted(grouped.items()):
        summary = {
            "early_hire_floor": floor,
            "day": day,
            "games": len(day_rows),
        }
        for field in metric_fields:
            summary[f"mean_{field}"] = mean([row[field] for row in day_rows])
        summaries.append(summary)
    return summaries


def diagnostic_summary(floor, rows):
    diagnostics = [row["_worker_diagnostics"] for row in rows]
    by_day = {
        day["day"]: day
        for diagnostic in diagnostics
        for day in diagnostic["days"]
    }
    # The dictionary above is only used for the required-key assertion.
    if not all(day in by_day for day in range(9)):
        raise ValueError(f"Diagnóstico incompleto para floor={floor}")

    games_by_day = {
        day: [
            next(item for item in diagnostic["days"] if item["day"] == day)
            for diagnostic in diagnostics
        ]
        for day in range(9)
    }
    day8 = games_by_day[8]
    melon_days = [
        diagnostic["first_melon_planting_day"]
        for diagnostic in diagnostics
        if diagnostic["first_melon_planting_day"] is not None
    ]
    productive_actions = [
        row["actions_dig"]
        + row["actions_plant"]
        + row["actions_water"]
        + row["actions_harvest"]
        for row in day8
    ]
    return {
        "early_hire_floor": floor,
        **{
            f"productive_tiles_day_{day}_mean": mean(
                [row["productive_tiles"] for row in games_by_day[day]]
            )
            for day in SNAPSHOT_DAYS
        },
        "hires_day_5_mean": mean(
            [row["hires"] for row in games_by_day[5]]
        ),
        "hires_day_8_mean": mean([row["hires"] for row in day8]),
        "hire_spend_day_8_mean": mean([row["hire_spend"] for row in day8]),
        "cash_day_8_mean": mean([row["cash"] for row in day8]),
        "seed_spend_day_8_mean": mean([row["seed_spend"] for row in day8]),
        "planted_wheat_day_8_mean": mean(
            [row["planted_wheat"] for row in day8]
        ),
        "planted_carrot_day_8_mean": mean(
            [row["planted_carrot"] for row in day8]
        ),
        "planted_melon_day_8_mean": mean(
            [row["planted_melon"] for row in day8]
        ),
        **{
            f"actions_{action}_day_8_mean": mean(
                [row[f"actions_{action}"] for row in day8]
            )
            for action in ACTION_TYPES
        },
        "worker_days_day_8_mean": mean([row["worker_days"] for row in day8]),
        "productive_actions_day_8_mean": mean(productive_actions),
        "productive_actions_per_worker_day": mean(
            [
                actions / row["worker_days"]
                for actions, row in zip(productive_actions, day8)
            ]
        ),
        "first_melon_planting_rate": len(melon_days) / len(diagnostics),
        "first_melon_planting_day_mean": mean(melon_days),
        "max_money_replay_error": max(
            diagnostic["max_money_replay_error"]
            for diagnostic in diagnostics
        ),
    }


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def add_control_deltas(results):
    control = next(result for result in results if result["early_hire_floor"] == 1)
    for result in results:
        for day in SNAPSHOT_DAYS:
            field = f"productive_tiles_day_{day}_mean"
            result[f"delta_productive_tiles_day_{day}_vs_control"] = (
                result[field] - control[field]
            )
        delta_hires = result["hires_day_5_mean"] - control["hires_day_5_mean"]
        result["delta_hires_day_5_vs_control"] = delta_hires
        result["delta_productive_tiles_per_delta_hire_day_5"] = (
            result["delta_productive_tiles_day_5_vs_control"] / delta_hires
            if delta_hires
            else 0.0
        )


def print_ranking(results):
    print()
    print("=" * 158)
    print("WORKER V1 - EARLY HIRE FLOOR GRID - TRAIN12")
    print("=" * 158)
    print(
        f"{'rank':>4} {'floor':>5} {'paired mean':>13} {'trimmed':>12} "
        f"{'median':>11} {'LCB95':>11} {'+/-/=':>10} {'tiles d1/3/5':>17} "
        f"{'hires':>7} {'hire $':>8} {'prod act/wd':>12} {'melon day':>10}"
    )
    for rank, result in enumerate(results, start=1):
        signs = (
            f"{result['positive_seeds']}/{result['negative_seeds']}/"
            f"{result['neutral_seeds']}"
        )
        tiles = (
            f"{result['productive_tiles_day_1_mean']:.1f}/"
            f"{result['productive_tiles_day_3_mean']:.1f}/"
            f"{result['productive_tiles_day_5_mean']:.1f}"
        )
        print(
            f"{rank:>4} {result['early_hire_floor']:>5} "
            f"${result['paired_margin_mean']:>+12,.2f} "
            f"${result['paired_trimmed_mean']:>+11,.2f} "
            f"${result['paired_margin_median']:>+10,.2f} "
            f"${result['lcb95']:>+10,.2f} {signs:>10} {tiles:>17} "
            f"{result['hires_day_8_mean']:>7.1f} "
            f"${result['hire_spend_day_8_mean']:>7,.2f} "
            f"{result['productive_actions_per_worker_day']:>12.2f} "
            f"{result['first_melon_planting_day_mean']:>10.2f}"
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=1000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--floors", type=int, nargs="+", default=FLOORS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/worker_v1_early_hire_floor_train12"),
    )
    args = parser.parse_args()
    if any(floor < 1 for floor in args.floors):
        raise ValueError("Los floors deben ser al menos 1")
    if 1 not in args.floors:
        raise ValueError("El grid debe incluir floor=1 como control")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    all_daily_rows = []
    all_daily_summaries = []
    for floor in args.floors:
        csv_path = args.output_dir / f"floor_{floor}.csv"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        if rows is not None:
            elapsed = 0.0
            source = "reused"
            print(f"Reutilizando EARLY_HIRE_FLOOR={floor}")
        else:
            started_at = time.perf_counter()
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v4",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                workers=args.workers,
                seed_start=args.seed_start,
                time_exponent=2.10,
                early_hire_floor=floor,
                first_expansion_min_day=0,
                first_expansion_min_productive_tiles=0,
                enable_goose_branch=False,
                enable_third_quadrant=False,
                collect_worker_diagnostics=True,
            )
            elapsed = time.perf_counter() - started_at
            source = "executed"
            for row in rows:
                row["_worker_diagnostics"] = json.loads(
                    row["early_worker_diagnostics_json"]
                )

        per_game_daily = daily_rows(floor, rows)
        all_daily_rows.extend(per_game_daily)
        all_daily_summaries.extend(aggregate_daily(floor, per_game_daily))
        result = summarize(2.10, rows, elapsed, source=source)
        result.pop("time_exponent")
        results.append({**result, **diagnostic_summary(floor, rows)})

    add_control_deltas(results)
    results.sort(
        key=lambda result: (
            result["paired_margin_mean"],
            result["paired_trimmed_mean"],
            result["paired_margin_median"],
            result["lcb95"],
            result["positive_seeds"],
        ),
        reverse=True,
    )
    write_csv(args.output_dir / "ranking.csv", results)
    write_csv(args.output_dir / "daily_diagnostics.csv", all_daily_rows)
    write_csv(args.output_dir / "daily_summary.csv", all_daily_summaries)
    print_ranking(results)


if __name__ == "__main__":
    main()
