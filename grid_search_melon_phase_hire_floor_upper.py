"""Worker V2 upper TRAIN12 grid, reusing floor 6 and running only 7–10."""

import argparse
import csv
import json
import math
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_early_hire_floor import load_rows, write_csv
from grid_search_melon_phase_hire_floor import (
    DIAGNOSTIC_MAX_DAY,
    aggregate_daily,
    daily_rows,
    diagnostic_summary,
    existing_elapsed_by_floor,
)
from grid_search_time_exponent import paired_margins, summarize


UPPER_FLOORS = (7, 8, 9, 10)
DISPLAY_FLOORS = (6, 7, 8, 9, 10)
REFERENCE_FLOORS = (5, 6)
MELON_DAYS = (5, 6, 7, 8, 10)
TILE_DAYS = (5, 6, 7, 8, 9, 10)
EXPECTED_FLOOR6 = {
    "paired_margin_mean": 4740.208333333333,
    "paired_trimmed_mean": 4688.85,
    "paired_margin_median": 3996.0,
    "lcb95": 3385.5914130611745,
    "positive_seeds": 12,
    "negative_seeds": 0,
    "neutral_seeds": 0,
}


def strict_load(path, seed_start, num_seeds):
    rows = load_rows(path, seed_start, num_seeds)
    if rows is None:
        raise ValueError(f"Artefacto ausente o incompatible: {path}")
    expected_seeds = set(range(seed_start, seed_start + num_seeds))
    seats_by_seed = {seed: set() for seed in expected_seeds}
    for row in rows:
        seats_by_seed[row["seed"]].add(row["seat_a"])
    if any(seats != {0, 1} for seats in seats_by_seed.values()):
        raise ValueError(f"El artefacto no contiene ambos asientos: {path}")
    return rows


def verify_floor6(rows):
    actual = summarize(2.10, rows, 0.0, source="reused")
    for field, expected in EXPECTED_FLOOR6.items():
        value = actual[field]
        if isinstance(expected, float):
            if not math.isclose(value, expected, rel_tol=0.0, abs_tol=1e-9):
                raise ValueError(
                    f"floor=6 no coincide en {field}: {value} != {expected}"
                )
        elif value != expected:
            raise ValueError(
                f"floor=6 no coincide en {field}: {value} != {expected}"
            )


def selected_diagnostics(floor, rows):
    result = diagnostic_summary(floor, rows)
    diagnostics = [row["_worker_diagnostics"] for row in rows]
    by_day = {
        day: [
            next(item for item in diagnostic["days"] if item["day"] == day)
            for diagnostic in diagnostics
        ]
        for day in range(DIAGNOSTIC_MAX_DAY + 1)
    }
    for day in MELON_DAYS:
        result[f"planted_melon_day_{day}_mean"] = statistics.mean(
            row["planted_melon"] for row in by_day[day]
        )
    return result


def marginal_comparison(floor, current_rows, previous_rows):
    current = paired_margins(current_rows)
    previous = paired_margins(previous_rows)
    if current.keys() != previous.keys():
        raise ValueError("R(f) requiere las mismas seeds para floors adyacentes")
    by_seed = []
    differences = []
    for seed in current:
        difference = current[seed] - previous[seed]
        differences.append(difference)
        by_seed.append(
            {
                "floor": floor,
                "previous_floor": floor - 1,
                "seed": seed,
                "paired_margin": current[seed],
                "previous_paired_margin": previous[seed],
                "r_difference": difference,
            }
        )
    mean_difference = statistics.mean(differences)
    deviation = statistics.stdev(differences) if len(differences) > 1 else 0.0
    margin_of_error = 1.96 * deviation / math.sqrt(len(differences))
    return by_seed, {
        "floor": floor,
        "previous_floor": floor - 1,
        "seeds": len(differences),
        "r_mean": mean_difference,
        "r_median": statistics.median(differences),
        "r_ci95_low": mean_difference - margin_of_error,
        "r_ci95_high": mean_difference + margin_of_error,
        "current_wins": sum(value > 0 for value in differences),
        "previous_wins": sum(value < 0 for value in differences),
        "ties": sum(value == 0 for value in differences),
    }


def print_ranking(results):
    print()
    print("=" * 178)
    print("WORKER V2 - UPPER MELON-PHASE HIRE FLOOR GRID - TRAIN12")
    print("=" * 178)
    print(
        f"{'rank':>4} {'floor':>5} {'paired mean':>13} {'trimmed':>12} "
        f"{'median':>11} {'LCB95':>11} {'+/-/=':>10} "
        f"{'melon d5/6/7/8/10':>23} {'R vs prev':>13} {'M day5':>9}"
    )
    for rank, result in enumerate(results, start=1):
        signs = (
            f"{result['positive_seeds']}/{result['negative_seeds']}/"
            f"{result['neutral_seeds']}"
        )
        melons = "/".join(
            f"{result[f'planted_melon_day_{day}_mean']:.1f}"
            for day in MELON_DAYS
        )
        print(
            f"{rank:>4} {result['melon_phase_hire_floor']:>5} "
            f"${result['paired_margin_mean']:>+12,.2f} "
            f"${result['paired_trimmed_mean']:>+11,.2f} "
            f"${result['paired_margin_median']:>+10,.2f} "
            f"${result['lcb95']:>+10,.2f} {signs:>10} {melons:>23} "
            f"${result['r_mean_vs_previous']:>+12,.2f} "
            f"{result['m_day5_vs_previous']:>9.3f}"
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=1000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--prior-dir",
        type=Path,
        default=Path("benchmarks/worker_v2_melon_phase_hire_floor_train12"),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/worker_v2_melon_phase_hire_floor_upper_train12"),
    )
    args = parser.parse_args()
    if args.seeds != 12 or args.seed_start != 1000:
        raise ValueError("Este experimento esta pre-registrado solo para 1000-1011")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    saved_elapsed = existing_elapsed_by_floor(args.output_dir / "ranking.csv")
    prior_elapsed = existing_elapsed_by_floor(args.prior_dir / "ranking.csv")
    rows_by_floor = {
        floor: strict_load(
            args.prior_dir / f"floor_{floor}.csv", args.seed_start, args.seeds
        )
        for floor in REFERENCE_FLOORS
    }
    verify_floor6(rows_by_floor[6])
    print("floor=6 verificado y reutilizado; floor=5 solo referencia marginal")

    elapsed_by_floor = {6: prior_elapsed.get(6, 0.0)}
    source_by_floor = {6: "reused-verified"}
    for floor in UPPER_FLOORS:
        csv_path = args.output_dir / f"floor_{floor}.csv"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        if rows is not None:
            elapsed_by_floor[floor] = saved_elapsed.get(floor, 0.0)
            source_by_floor[floor] = "reused"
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
            elapsed_by_floor[floor] = time.perf_counter() - started_at
            source_by_floor[floor] = "executed"
            for row in rows:
                row["_worker_diagnostics"] = json.loads(
                    row["early_worker_diagnostics_json"]
                )
        rows_by_floor[floor] = rows

    diagnostic_by_floor = {
        floor: selected_diagnostics(floor, rows_by_floor[floor])
        for floor in range(5, 11)
    }
    marginal_rows = []
    marginal_summaries = []
    marginal_by_floor = {}
    for floor in DISPLAY_FLOORS:
        by_seed, marginal = marginal_comparison(
            floor, rows_by_floor[floor], rows_by_floor[floor - 1]
        )
        current_diag = diagnostic_by_floor[floor]
        previous_diag = diagnostic_by_floor[floor - 1]
        delta_melons = (
            current_diag["planted_melon_day_5_mean"]
            - previous_diag["planted_melon_day_5_mean"]
        )
        delta_hires = (
            current_diag["hires_day_5_mean"]
            - previous_diag["hires_day_5_mean"]
        )
        marginal.update(
            {
                "delta_melons_day_5": delta_melons,
                "delta_hires_day_5": delta_hires,
                "m_day5": delta_melons / delta_hires if delta_hires else 0.0,
            }
        )
        marginal_rows.extend(by_seed)
        marginal_summaries.append(marginal)
        marginal_by_floor[floor] = marginal

    results = []
    all_daily_rows = []
    all_daily_summaries = []
    for floor in DISPLAY_FLOORS:
        rows = rows_by_floor[floor]
        per_game_daily = daily_rows(floor, rows)
        all_daily_rows.extend(per_game_daily)
        all_daily_summaries.extend(aggregate_daily(floor, per_game_daily))
        result = summarize(
            2.10,
            rows,
            elapsed_by_floor[floor],
            source=source_by_floor[floor],
        )
        result.pop("time_exponent")
        marginal = marginal_by_floor[floor]
        results.append(
            {
                **result,
                **diagnostic_by_floor[floor],
                "r_mean_vs_previous": marginal["r_mean"],
                "r_median_vs_previous": marginal["r_median"],
                "m_day5_vs_previous": marginal["m_day5"],
            }
        )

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
    write_csv(args.output_dir / "marginal_comparisons.csv", marginal_summaries)
    write_csv(args.output_dir / "marginal_by_seed.csv", marginal_rows)
    write_csv(args.output_dir / "daily_diagnostics.csv", all_daily_rows)
    write_csv(args.output_dir / "daily_summary.csv", all_daily_summaries)
    print_ranking(results)


if __name__ == "__main__":
    main()
