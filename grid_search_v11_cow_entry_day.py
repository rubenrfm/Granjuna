"""Animals V9: re-optimize Cow infrastructure start for V11's ten-Cow herd."""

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
from grid_search_time_exponent import summarize


DAYS = (4, 5, 6, 7, 8, 9, 10)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=56000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--days", type=int, nargs="+", default=DAYS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/animals_v9_v11_cow_entry_day_train12"),
    )
    args = parser.parse_args()
    if 8 not in args.days or any(day < 0 for day in args.days):
        raise ValueError("Grid must include exact V11 control day 8")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for day in args.days:
        csv_path = args.output_dir / f"cow_day_{day}.csv"
        telemetry_path = args.output_dir / f"cow_day_{day}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v11",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=telemetry_path,
                workers=args.workers,
                seed_start=args.seed_start,
                cow_branch_min_day=day,
            )
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            source = "reused"

        result = summarize(float(day), rows, 0, source=source)
        result.pop("time_exponent")
        result["cow_branch_min_day"] = day
        result.update(animal_diagnostics(telemetry))
        results.append(result)
        if day == 8 and any(value != 0 for value in paired_by_seed(rows).values()):
            raise RuntimeError("Day 8 failed exact V11 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    for row in results:
        print(
            f"day={row['cow_branch_min_day']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, first buy/live="
            f"{row['first_purchase_day_mean']:.2f}/{row['first_live_day_mean']:.2f}, "
            f"bought/live={row['cow_bought_mean']:.2f}/{row['max_live_cows_mean']:.2f}, "
            f"milk=${row['milk_revenue_mean']:,.0f}, "
            f"wheat=${row['wheat_product_spend_mean']:,.0f}"
        )


if __name__ == "__main__":
    main()
