"""Animals V16: vary only purchased Wheat buffer per live animal."""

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


BUFFERS = (0, 1, 2, 3, 4)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=83000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--buffers", type=int, nargs="+", default=BUFFERS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/animals_v16_v15_feed_wheat_buffer_train12"),
    )
    args = parser.parse_args()
    if 2 not in args.buffers or any(value < 0 for value in args.buffers):
        raise ValueError("Grid must include exact V15 control buffer 2")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for buffer in args.buffers:
        csv_path = args.output_dir / f"wheat_buffer_{buffer}.csv"
        telemetry_path = args.output_dir / f"wheat_buffer_{buffer}.telemetry.json"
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
                animal_feed_wheat_buffer=buffer,
            )
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            source = "reused"

        result = summarize(float(buffer), rows, 0, source=source)
        result.pop("time_exponent")
        result["animal_feed_wheat_buffer"] = buffer
        result.update(animal_diagnostics(telemetry))
        results.append(result)
        if buffer == 2 and any(value != 0 for value in paired_by_seed(rows).values()):
            raise RuntimeError("Wheat buffer 2 failed exact V15 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    for row in results:
        print(
            f"buffer={row['animal_feed_wheat_buffer']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, wheat=${row['wheat_product_spend_mean']:,.0f}, "
            f"feed={row['feed_actions_mean']:.1f}, milk=${row['milk_revenue_mean']:,.0f}, "
            f"fert=${row['fertilizer_revenue_mean']:,.0f}"
        )


if __name__ == "__main__":
    main()
