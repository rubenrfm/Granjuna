"""Land V3 TRAIN12 grid: gate the first expansion by productive tiles."""

import argparse
import csv
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import LAND_DIAGNOSTIC_FIELDS, benchmark
from grid_search_time_exponent import summarize


THRESHOLDS = (0, 8, 12, 16, 20, 22, 24, 26)


def mean(values):
    return statistics.mean(values) if values else 0.0


def median(values):
    return statistics.median(values) if values else 0.0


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
    if not set(LAND_DIAGNOSTIC_FIELDS).issubset(rows[0]):
        return None
    for row in rows:
        row["seed"] = int(row["seed"])
        row["seat_a"] = int(row["seat_a"])
        for field in ("reward_a", "reward_b", "margin"):
            row[field] = float(row[field])
        for field in LAND_DIAGNOSTIC_FIELDS:
            row[field] = None if row[field] == "" else float(row[field])
    return rows


def aggregate_diagnostics(threshold, rows):
    expanded = [row for row in rows if row["first_expansion_day_a"] is not None]
    first_days = [row["first_expansion_day_a"] for row in expanded]
    productive_before = [
        row["productive_tiles_before_first_expansion_a"] for row in expanded
    ]
    cash_before = [row["cash_before_first_expansion_a"] for row in expanded]
    cash_after = [row["cash_after_first_expansion_a"] for row in expanded]
    return {
        "first_expansion_min_productive_tiles": threshold,
        "first_expansion_rate": len(expanded) / len(rows),
        "first_expansion_games": len(expanded),
        "actual_first_expansion_day_mean": mean(first_days),
        "actual_first_expansion_day_median": median(first_days),
        "productive_tiles_at_expansion_mean": mean(productive_before),
        "productive_tiles_at_expansion_median": median(productive_before),
        "peak_productive_tiles_mean": mean(
            [row["peak_productive_tiles_a"] for row in rows]
        ),
        "peak_productive_tiles_max": max(
            row["peak_productive_tiles_a"] for row in rows
        ),
        "cash_before_expansion_mean": mean(cash_before),
        "cash_after_expansion_mean": mean(cash_after),
        "cash_change_around_expansion_mean": mean(
            [after - before for before, after in zip(cash_before, cash_after)]
        ),
    }


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def print_ranking(results):
    print()
    print("=" * 152)
    print("LAND V3 - FIRST EXPANSION PRODUCTIVE-TILE GRID - TRAIN12")
    print("=" * 152)
    print(
        f"{'rank':>4} {'T':>3} {'paired mean':>13} {'trimmed':>12} "
        f"{'median':>11} {'LCB95':>11} {'+/-/=':>10} {'expand':>8} "
        f"{'day':>7} {'tiles@buy':>10} {'peak':>7} {'cash b/a':>19}"
    )
    for rank, result in enumerate(results, start=1):
        signs = (
            f"{result['positive_seeds']}/{result['negative_seeds']}/"
            f"{result['neutral_seeds']}"
        )
        cash = (
            f"{result['cash_before_expansion_mean']:.0f}/"
            f"{result['cash_after_expansion_mean']:.0f}"
        )
        print(
            f"{rank:>4} {result['first_expansion_min_productive_tiles']:>3} "
            f"${result['paired_margin_mean']:>+12,.2f} "
            f"${result['paired_trimmed_mean']:>+11,.2f} "
            f"${result['paired_margin_median']:>+10,.2f} "
            f"${result['lcb95']:>+10,.2f} {signs:>10} "
            f"{result['first_expansion_rate']:>7.1%} "
            f"{result['actual_first_expansion_day_mean']:>7.2f} "
            f"{result['productive_tiles_at_expansion_mean']:>10.2f} "
            f"{result['peak_productive_tiles_mean']:>7.2f} {cash:>19}"
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=1000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--thresholds", type=int, nargs="+", default=THRESHOLDS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/land_v3_productive_threshold_grid_train12"),
    )
    args = parser.parse_args()
    if any(threshold < 0 for threshold in args.thresholds):
        raise ValueError("Los umbrales de ocupación no pueden ser negativos")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for threshold in args.thresholds:
        csv_path = args.output_dir / f"threshold_{threshold:02d}.csv"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        if rows is not None:
            elapsed = 0.0
            source = "reused"
            print(f"Reutilizando T={threshold}")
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
                first_expansion_min_day=0,
                first_expansion_min_productive_tiles=threshold,
                enable_goose_branch=False,
                enable_third_quadrant=False,
                collect_land_diagnostics=True,
            )
            elapsed = time.perf_counter() - started_at
            source = "executed"

        result = summarize(2.10, rows, elapsed, source=source)
        result.pop("time_exponent")
        results.append({**result, **aggregate_diagnostics(threshold, rows)})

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
    print_ranking(results)


if __name__ == "__main__":
    main()
