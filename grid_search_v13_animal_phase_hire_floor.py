"""Workers V7: re-optimize late hire floor after V13's day-15 Cow transition."""

import argparse
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_animal_phase_hire_floor import late_worker_diagnostics
from grid_search_late_cows import (
    animal_diagnostics,
    load_rows,
    load_telemetry,
    paired_by_seed,
    write_csv,
)
from grid_search_time_exponent import summarize


FLOORS = (4, 5, 6, 7, 8)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=68000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--floors", type=int, nargs="+", default=FLOORS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/workers_v7_v13_animal_floor_train12"),
    )
    args = parser.parse_args()
    if 5 not in args.floors or any(floor < 1 for floor in args.floors):
        raise ValueError("Grid must include exact V13 control floor 5")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for floor in args.floors:
        csv_path = args.output_dir / f"floor_{floor}.csv"
        telemetry_path = args.output_dir / f"floor_{floor}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v13",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=telemetry_path,
                workers=args.workers,
                seed_start=args.seed_start,
                animal_phase_hire_floor=floor,
            )
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            source = "reused"

        result = summarize(float(floor), rows, 0, source=source)
        result.pop("time_exponent")
        result["animal_phase_hire_floor"] = floor
        result.update(late_worker_diagnostics(telemetry))
        result.update(animal_diagnostics(telemetry))
        results.append(result)
        if floor == 5 and any(value != 0 for value in paired_by_seed(rows).values()):
            raise RuntimeError("Floor 5 failed exact V13 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    for row in results:
        print(
            f"floor={row['animal_phase_hire_floor']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, late_hires={row['late_hires_mean']:.2f}, "
            f"util={row['late_action_utilization_mean']:.3f}, "
            f"milk=${row['milk_revenue_mean']:,.0f}, "
            f"wheat=${row['wheat_product_spend_mean']:,.0f}"
        )


if __name__ == "__main__":
    main()
