"""Animals V14: re-optimize the early Cow stage for V15's 13-Cow herd."""

import argparse
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_late_cows import (
    animal_diagnostics,
    load_rows,
    load_telemetry,
    paired_by_seed,
    write_csv,
)
from grid_search_melon_score_weight import crop_diagnostics
from grid_search_time_exponent import summarize


CAPACITIES = (6, 8, 10, 12, 13)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=77000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--capacities", type=int, nargs="+", default=CAPACITIES)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/animals_v14_v15_early_cows_train12"),
    )
    args = parser.parse_args()
    if 8 not in args.capacities or any(value < 0 or value > 13 for value in args.capacities):
        raise ValueError("Grid must include exact V15 control 8 and stay within 0..13")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for capacity in args.capacities:
        csv_path = args.output_dir / f"early_cows_{capacity}.csv"
        telemetry_path = args.output_dir / f"early_cows_{capacity}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v15",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=telemetry_path,
                workers=args.workers,
                seed_start=args.seed_start,
                early_cow_capacity=capacity,
            )
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            source = "reused"

        result = summarize(float(capacity), rows, 0, source=source)
        result.pop("time_exponent")
        result["early_cow_capacity"] = capacity
        result.update(animal_diagnostics(telemetry))
        result.update(crop_diagnostics(telemetry))
        results.append(result)
        if capacity == 8 and any(value != 0 for value in paired_by_seed(rows).values()):
            raise RuntimeError("Early capacity 8 failed exact V15 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    for row in results:
        print(
            f"early={row['early_cow_capacity']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, first/live="
            f"{row['first_purchase_day_mean']:.2f}/{row['first_live_day_mean']:.2f}, "
            f"milk=${row['milk_revenue_mean']:,.0f}, "
            f"melon=${row['revenue_melon_mean']:,.0f}, "
            f"W/M planted={row['planted_wheat_mean']:.1f}/"
            f"{row['planted_melon_mean']:.1f}"
        )


if __name__ == "__main__":
    main()
