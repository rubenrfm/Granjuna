"""Land V1 TRAIN grid against frozen Baseline V2."""

import argparse
import csv
import json
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_time_exponent import load_reusable_rows, summarize


MIN_DAYS = (0, 2, 4, 6, 8, 10, 12, 14, 16, 30)
PRODUCTS = (
    "WHEAT",
    "CARROT",
    "TOMATO",
    "STRAWBERRY",
    "MELON",
    "EGG",
    "MILK",
    "WOOL",
    "FERTILIZER",
)


def mean(values):
    return statistics.mean(values) if values else 0.0


def median(values):
    return statistics.median(values) if values else 0.0


def load_telemetry(path, seed_start, num_seeds):
    with path.open(encoding="utf-8") as file:
        records = json.load(file)
    expected_seeds = set(range(seed_start, seed_start + num_seeds))
    actual_seeds = {int(record["seed"]) for record in records}
    if len(records) != num_seeds * 2 or actual_seeds != expected_seeds:
        raise ValueError(f"Telemetría incompatible: {path}")
    return records


def snapshot_for_day(record, target_day):
    matches = [
        day["a"] for day in record["days"] if int(day["day"]) == target_day
    ]
    return matches[-1] if matches else None


def game_diagnostic(configured_min_day, record):
    final = record["days"][-1]["a"]
    purchase_days = final["land_purchase_days"]
    before_first = [
        day["a"]["land_utilization"]
        for day in record["days"]
        if int(day["a"]["quadrants"]) == 1
    ]
    peak_productive = max(
        day["a"]["productive_tiles"] for day in record["days"]
    )
    day14 = snapshot_for_day(record, 14)
    row = {
        "configured_min_day": configured_min_day,
        "seed": record["seed"],
        "seat": record["seat_a"],
        "actual_first_expansion_day": purchase_days[0] if purchase_days else None,
        "actual_second_expansion_day": purchase_days[1] if len(purchase_days) > 1 else None,
        "max_pre_first_expansion_utilization": max(before_first, default=0.0),
        "peak_productive_tiles": peak_productive,
        "final_money": final["money"],
        "move_actions": final["cumulative_actions_issued_by_type"].get("MOVE", 0),
        "land_spend": final["cumulative_land_spend"],
        "seed_spend": final["cumulative_seed_spend"],
        "animal_spend": final["cumulative_animal_spend"],
        "product_spend": final["cumulative_product_spend"],
        "day14_cash": day14["money"] if day14 else None,
        "day14_land_spend": day14["cumulative_land_spend"] if day14 else None,
        "day14_seed_spend": day14["cumulative_seed_spend"] if day14 else None,
        "day14_animal_spend": day14["cumulative_animal_spend"] if day14 else None,
        "day14_product_spend": day14["cumulative_product_spend"] if day14 else None,
    }
    for product in PRODUCTS:
        key = product.lower()
        row[f"revenue_{key}"] = final["cumulative_revenue_by_product"].get(
            product, 0.0
        )
        row[f"day14_revenue_{key}"] = (
            day14["cumulative_revenue_by_product"].get(product, 0.0)
            if day14
            else None
        )
    return row


def aggregate_diagnostics(configured_min_day, records):
    game_rows = [game_diagnostic(configured_min_day, record) for record in records]
    first_days = [
        row["actual_first_expansion_day"]
        for row in game_rows
        if row["actual_first_expansion_day"] is not None
    ]
    second_days = [
        row["actual_second_expansion_day"]
        for row in game_rows
        if row["actual_second_expansion_day"] is not None
    ]
    summary = {
        "first_expansion_min_day": configured_min_day,
        "first_expansion_rate": len(first_days) / len(game_rows),
        "actual_first_expansion_mean": mean(first_days),
        "actual_first_expansion_median": median(first_days),
        "second_expansion_rate": len(second_days) / len(game_rows),
        "actual_second_expansion_mean": mean(second_days),
        "actual_second_expansion_median": median(second_days),
        "mean_final_money": mean([row["final_money"] for row in game_rows]),
        "mean_move_actions": mean([row["move_actions"] for row in game_rows]),
        "mean_peak_productive_tiles": mean(
            [row["peak_productive_tiles"] for row in game_rows]
        ),
        "mean_max_pre_first_expansion_utilization": mean(
            [row["max_pre_first_expansion_utilization"] for row in game_rows]
        ),
        "mean_land_spend": mean([row["land_spend"] for row in game_rows]),
        "mean_seed_spend": mean([row["seed_spend"] for row in game_rows]),
        "mean_animal_spend": mean([row["animal_spend"] for row in game_rows]),
        "mean_product_spend": mean([row["product_spend"] for row in game_rows]),
        "mean_day14_cash": mean([row["day14_cash"] for row in game_rows]),
        "mean_day14_land_spend": mean(
            [row["day14_land_spend"] for row in game_rows]
        ),
        "mean_day14_seed_spend": mean(
            [row["day14_seed_spend"] for row in game_rows]
        ),
        "mean_day14_animal_spend": mean(
            [row["day14_animal_spend"] for row in game_rows]
        ),
        "mean_day14_product_spend": mean(
            [row["day14_product_spend"] for row in game_rows]
        ),
    }
    for product in PRODUCTS:
        key = product.lower()
        summary[f"mean_revenue_{key}"] = mean(
            [row[f"revenue_{key}"] for row in game_rows]
        )
        summary[f"mean_day14_revenue_{key}"] = mean(
            [row[f"day14_revenue_{key}"] for row in game_rows]
        )
    return game_rows, summary


def valid_existing_pair(csv_path, telemetry_path, seed_start, num_seeds):
    if not csv_path.is_file() or not telemetry_path.is_file():
        return None
    rows = load_reusable_rows(csv_path, seed_start, num_seeds)
    records = load_telemetry(telemetry_path, seed_start, num_seeds)
    return rows, records


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def print_ranking(results):
    print()
    print("=" * 132)
    print("LAND V1 - TRAIN12 RANKING")
    print("=" * 132)
    print(
        f"{'rank':>4} {'min':>4} {'paired mean':>13} {'trimmed':>12} "
        f"{'median':>11} {'LCB95':>11} {'+/-/=':>10} {'first day':>10} "
        f"{'second':>8} {'moves':>8} {'land $':>9}"
    )
    for rank, result in enumerate(results, start=1):
        signs = (
            f"{result['positive_seeds']}/{result['negative_seeds']}/"
            f"{result['neutral_seeds']}"
        )
        print(
            f"{rank:>4} {result['first_expansion_min_day']:>4} "
            f"${result['paired_margin_mean']:>+12,.2f} "
            f"${result['paired_trimmed_mean']:>+11,.2f} "
            f"${result['paired_margin_median']:>+10,.2f} "
            f"${result['lcb95']:>+10,.2f} {signs:>10} "
            f"{result['actual_first_expansion_mean']:>10.2f} "
            f"{result['actual_second_expansion_mean']:>8.2f} "
            f"{result['mean_move_actions']:>8.1f} "
            f"${result['mean_land_spend']:>8,.2f}"
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=1000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--min-days", type=int, nargs="+", default=MIN_DAYS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/land_v1_grid_train12"),
    )
    args = parser.parse_args()
    if any(day < 0 for day in args.min_days):
        raise ValueError("Los días mínimos no pueden ser negativos")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    all_game_diagnostics = []
    for min_day in args.min_days:
        label = f"{min_day:02d}"
        csv_path = args.output_dir / f"min_day_{label}.csv"
        telemetry_path = args.output_dir / f"min_day_{label}_telemetry.json"
        existing = valid_existing_pair(
            csv_path, telemetry_path, args.seed_start, args.seeds
        )
        if existing is not None:
            rows, records = existing
            elapsed = 0.0
            source = "reused"
            print(f"Reutilizando FIRST_EXPANSION_MIN_DAY={min_day}")
        else:
            started_at = time.perf_counter()
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v2",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                workers=args.workers,
                telemetry_filename=telemetry_path,
                seed_start=args.seed_start,
                time_exponent=2.10,
                first_expansion_min_day=min_day,
            )
            elapsed = time.perf_counter() - started_at
            source = "executed"
            records = load_telemetry(telemetry_path, args.seed_start, args.seeds)

        game_diagnostics, diagnostic_summary = aggregate_diagnostics(
            min_day, records
        )
        all_game_diagnostics.extend(game_diagnostics)
        result = summarize(2.10, rows, elapsed, source=source)
        result.pop("time_exponent")
        results.append({**result, **diagnostic_summary})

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
    print_ranking(results)
    write_csv(args.output_dir / "ranking.csv", results)
    write_csv(args.output_dir / "diagnostics_by_game.csv", all_game_diagnostics)
    print(f"Ranking: {(args.output_dir / 'ranking.csv').resolve()}")
    print(
        f"Diagnostics: "
        f"{(args.output_dir / 'diagnostics_by_game.csv').resolve()}"
    )


if __name__ == "__main__":
    main()
