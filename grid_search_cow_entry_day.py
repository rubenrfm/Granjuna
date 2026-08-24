"""Animals V3: Cow entry-day grid on virgin TRAIN12 seeds."""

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


DAYS = (9, 11, 13, 15, 17, 19)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=17000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--days", type=int, nargs="+", default=DAYS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/animals_v3_cow_entry_day_train12"),
    )
    args = parser.parse_args()
    if 15 not in args.days or any(day < 0 for day in args.days):
        raise ValueError("Grid must include promoted control day 15 and no negatives")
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
                agent_b="baseline_v6",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=telemetry_path,
                workers=args.workers,
                seed_start=args.seed_start,
                max_cows=5,
                cow_branch_min_day=day,
            )
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            source = "reused"

        result = summarize(float(day), rows, 0.0, source=source)
        result.pop("time_exponent")
        result["cow_branch_min_day"] = day
        result.update(animal_diagnostics(telemetry))
        results.append(result)
        if day == 15 and any(margin != 0 for margin in paired_by_seed(rows).values()):
            raise RuntimeError("Day-15 control failed exact frozen V6 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    print("\nANIMALS V3 — COW ENTRY DAY TRAIN12")
    print(
        f"{'rank':>4} {'day':>4} {'mean':>12} {'trimmed':>12} {'median':>12} "
        f"{'LCB95':>12} {'+/-/=':>9} {'first/live':>12} {'bought/live':>13} "
        f"{'milk$':>10} {'wheat$':>10}"
    )
    for rank, row in enumerate(results, 1):
        signs = f"{row['positive_seeds']}/{row['negative_seeds']}/{row['neutral_seeds']}"
        first_live = f"{row['first_purchase_day_mean']:.1f}/{row['first_live_day_mean']:.1f}"
        bought_live = f"{row['cow_bought_mean']:.2f}/{row['max_live_cows_mean']:.2f}"
        print(
            f"{rank:>4} {row['cow_branch_min_day']:>4} "
            f"${row['paired_margin_mean']:>+11,.2f} "
            f"${row['paired_trimmed_mean']:>+11,.2f} "
            f"${row['paired_margin_median']:>+11,.2f} "
            f"${row['lcb95']:>+11,.2f} {signs:>9} {first_live:>12} "
            f"{bought_live:>13} ${row['milk_revenue_mean']:>9,.2f} "
            f"${row['wheat_product_spend_mean']:>9,.2f}"
        )


if __name__ == "__main__":
    main()
