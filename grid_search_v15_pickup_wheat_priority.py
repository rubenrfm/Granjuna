"""Animals V17: tune feed-Wheat pickup priority under saturated V15 labor."""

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


PRIORITIES = (400, 600, 800, 1000, 1200)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=86000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--priorities", type=int, nargs="+", default=PRIORITIES)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/animals_v17_v15_pickup_wheat_priority_train12"),
    )
    args = parser.parse_args()
    if 600 not in args.priorities or any(value < 0 for value in args.priorities):
        raise ValueError("Grid must include exact V15 control priority 600")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for priority in args.priorities:
        csv_path = args.output_dir / f"pickup_priority_{priority}.csv"
        telemetry_path = args.output_dir / f"pickup_priority_{priority}.telemetry.json"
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
                pickup_wheat_priority=priority,
            )
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            source = "reused"

        result = summarize(float(priority), rows, 0, source=source)
        result.pop("time_exponent")
        result["pickup_wheat_priority"] = priority
        result.update(animal_diagnostics(telemetry))
        results.append(result)
        if priority == 600 and any(value != 0 for value in paired_by_seed(rows).values()):
            raise RuntimeError("Pickup priority 600 failed exact V15 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    for row in results:
        print(
            f"priority={row['pickup_wheat_priority']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, feed={row['feed_actions_mean']:.1f}, "
            f"milk=${row['milk_revenue_mean']:,.0f}, wheat=${row['wheat_product_spend_mean']:,.0f}, "
            f"repl={row['replacement_proxy_mean']:.2f}"
        )


if __name__ == "__main__":
    main()
