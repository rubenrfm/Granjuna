"""Animals V8: re-optimize Cow capacity after V10 removes land expansion."""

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


TARGETS = (3, 4, 5, 6, 7, 8)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=47000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--targets", type=int, nargs="+", default=TARGETS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/animals_v8_v10_cow_capacity_train12"),
    )
    args = parser.parse_args()
    if 7 not in args.targets or any(target < 0 for target in args.targets):
        raise ValueError("Grid must include exact V10 control capacity 7")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for target in args.targets:
        csv_path = args.output_dir / f"max_cows_{target}.csv"
        telemetry_path = args.output_dir / f"max_cows_{target}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v10",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=telemetry_path,
                workers=args.workers,
                seed_start=args.seed_start,
                max_cows=target,
            )
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            source = "reused"
        result = summarize(float(target), rows, 0, source=source)
        result.pop("time_exponent")
        result["max_cows"] = target
        result.update(animal_diagnostics(telemetry))
        results.append(result)
        if target == 7 and any(
            value != 0 for value in paired_by_seed(rows).values()
        ):
            raise RuntimeError("MAX_COWS=7 failed exact V10 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    for row in results:
        print(
            f"cows={row['max_cows']}: mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, bought/live="
            f"{row['cow_bought_mean']:.2f}/{row['max_live_cows_mean']:.2f}, "
            f"milk=${row['milk_revenue_mean']:,.2f}, "
            f"wheat=${row['wheat_product_spend_mean']:,.2f}"
        )


if __name__ == "__main__":
    main()
