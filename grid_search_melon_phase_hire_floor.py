"""Worker V2 TRAIN12 grid: aggressive hires only during days 4–8."""

import argparse
import csv
import json
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_early_hire_floor import ACTION_TYPES, load_rows, mean, write_csv
from grid_search_time_exponent import summarize


FLOORS = (1, 2, 3, 4, 5, 6)
DIAGNOSTIC_MAX_DAY = 10
KEY_DAYS = (4, 5, 6, 7, 8, 9, 10)
PLANTING_DAYS = (5, 8, 10)


def daily_rows(floor, rows):
    result = []
    for row in rows:
        diagnostic = row["_worker_diagnostics"]
        for day in diagnostic["days"]:
            result.append(
                {
                    "melon_phase_hire_floor": floor,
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
    identity = {
        "melon_phase_hire_floor",
        "seed",
        "seat_a",
        "day",
        "first_melon_planting_day",
        "max_money_replay_error",
    }
    metric_fields = [field for field in rows[0] if field not in identity]
    summaries = []
    for day, day_rows in sorted(grouped.items()):
        summary = {
            "melon_phase_hire_floor": floor,
            "day": day,
            "games": len(day_rows),
        }
        for field in metric_fields:
            summary[f"mean_{field}"] = mean([row[field] for row in day_rows])
        summaries.append(summary)
    return summaries


def diagnostic_summary(floor, rows):
    diagnostics = [row["_worker_diagnostics"] for row in rows]
    games_by_day = {}
    for day in range(DIAGNOSTIC_MAX_DAY + 1):
        games_by_day[day] = [
            next(
                item
                for item in diagnostic["days"]
                if item["day"] == day
            )
            for diagnostic in diagnostics
        ]
    day10 = games_by_day[10]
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
        for row in day10
    ]
    result = {
        "melon_phase_hire_floor": floor,
        "hires_day_5_mean": mean(
            [row["hires"] for row in games_by_day[5]]
        ),
        "hires_day_8_mean": mean(
            [row["hires"] for row in games_by_day[8]]
        ),
        "hires_day_10_mean": mean([row["hires"] for row in day10]),
        "hire_spend_day_10_mean": mean(
            [row["hire_spend"] for row in day10]
        ),
        "seed_spend_day_10_mean": mean(
            [row["seed_spend"] for row in day10]
        ),
        "worker_days_day_10_mean": mean(
            [row["worker_days"] for row in day10]
        ),
        "productive_actions_day_10_mean": mean(productive_actions),
        "productive_actions_per_worker_day": mean(
            [
                actions / row["worker_days"]
                for actions, row in zip(productive_actions, day10)
            ]
        ),
        "first_melon_planting_rate": len(melon_days) / len(diagnostics),
        "first_melon_planting_day_mean": mean(melon_days),
        "max_money_replay_error": max(
            diagnostic["max_money_replay_error"]
            for diagnostic in diagnostics
        ),
    }
    for day in KEY_DAYS:
        result[f"productive_tiles_day_{day}_mean"] = mean(
            [row["productive_tiles"] for row in games_by_day[day]]
        )
        result[f"cash_day_{day}_mean"] = mean(
            [row["cash"] for row in games_by_day[day]]
        )
        result[f"seed_spend_day_{day}_mean"] = mean(
            [row["seed_spend"] for row in games_by_day[day]]
        )
        result[f"hire_spend_day_{day}_mean"] = mean(
            [row["hire_spend"] for row in games_by_day[day]]
        )
    for day in PLANTING_DAYS:
        for crop in ("wheat", "carrot", "melon"):
            result[f"planted_{crop}_day_{day}_mean"] = mean(
                [row[f"planted_{crop}"] for row in games_by_day[day]]
            )
    for action in ACTION_TYPES:
        result[f"actions_{action}_day_10_mean"] = mean(
            [row[f"actions_{action}"] for row in day10]
        )
    return result


def add_control_deltas(results):
    control = next(
        result for result in results if result["melon_phase_hire_floor"] == 1
    )
    for result in results:
        for day in PLANTING_DAYS:
            melon_field = f"planted_melon_day_{day}_mean"
            result[f"delta_melon_day_{day}_vs_control"] = (
                result[melon_field] - control[melon_field]
            )
        for day in KEY_DAYS:
            tile_field = f"productive_tiles_day_{day}_mean"
            result[f"delta_productive_tiles_day_{day}_vs_control"] = (
                result[tile_field] - control[tile_field]
            )
        for day in (5, 8, 10):
            hires_field = f"hires_day_{day}_mean"
            delta_hires = result[hires_field] - control[hires_field]
            result[f"delta_hires_day_{day}_vs_control"] = delta_hires
            delta_melon = result[f"delta_melon_day_{day}_vs_control"]
            result[f"melon_per_additional_hire_day_{day}"] = (
                delta_melon / delta_hires if delta_hires else 0.0
            )


def existing_elapsed_by_floor(path):
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as file:
        return {
            int(row["melon_phase_hire_floor"]): float(row["elapsed_seconds"])
            for row in csv.DictReader(file)
        }


def print_ranking(results):
    print()
    print("=" * 170)
    print("WORKER V2 - MELON-PHASE HIRE FLOOR GRID - TRAIN12")
    print("=" * 170)
    print(
        f"{'rank':>4} {'floor':>5} {'paired mean':>13} {'trimmed':>12} "
        f"{'median':>11} {'LCB95':>11} {'+/-/=':>10} {'melon d5/8/10':>17} "
        f"{'dHires8':>8} {'melon/dH':>9} {'tiles d4/8/10':>17} {'cash10':>10}"
    )
    for rank, result in enumerate(results, start=1):
        signs = (
            f"{result['positive_seeds']}/{result['negative_seeds']}/"
            f"{result['neutral_seeds']}"
        )
        melons = (
            f"{result['planted_melon_day_5_mean']:.1f}/"
            f"{result['planted_melon_day_8_mean']:.1f}/"
            f"{result['planted_melon_day_10_mean']:.1f}"
        )
        tiles = (
            f"{result['productive_tiles_day_4_mean']:.1f}/"
            f"{result['productive_tiles_day_8_mean']:.1f}/"
            f"{result['productive_tiles_day_10_mean']:.1f}"
        )
        print(
            f"{rank:>4} {result['melon_phase_hire_floor']:>5} "
            f"${result['paired_margin_mean']:>+12,.2f} "
            f"${result['paired_trimmed_mean']:>+11,.2f} "
            f"${result['paired_margin_median']:>+10,.2f} "
            f"${result['lcb95']:>+10,.2f} {signs:>10} {melons:>17} "
            f"{result['delta_hires_day_8_vs_control']:>8.2f} "
            f"{result['melon_per_additional_hire_day_8']:>9.2f} "
            f"{tiles:>17} ${result['cash_day_10_mean']:>9,.2f}"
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
        default=Path("benchmarks/worker_v2_melon_phase_hire_floor_train12"),
    )
    args = parser.parse_args()
    if any(floor < 1 for floor in args.floors):
        raise ValueError("Los floors deben ser al menos 1")
    if 1 not in args.floors:
        raise ValueError("El grid debe incluir floor=1 como control")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    saved_elapsed = existing_elapsed_by_floor(args.output_dir / "ranking.csv")
    results = []
    all_daily_rows = []
    all_daily_summaries = []
    for floor in args.floors:
        csv_path = args.output_dir / f"floor_{floor}.csv"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        if rows is not None:
            elapsed = saved_elapsed.get(floor, 0.0)
            source = "reused"
            print(f"Reutilizando MELON_PHASE_HIRE_FLOOR={floor}")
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
                early_hire_floor=1,
                melon_phase_hire_floor=floor,
                first_expansion_min_day=0,
                first_expansion_min_productive_tiles=0,
                enable_goose_branch=False,
                enable_third_quadrant=False,
                collect_worker_diagnostics=True,
                worker_diagnostics_max_day=DIAGNOSTIC_MAX_DAY,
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
