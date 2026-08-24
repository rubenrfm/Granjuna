"""Workers V4: start day of V9's promoted late hire floor 5."""

from __future__ import annotations

import argparse
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_late_cows import (
    animal_diagnostics,
    load_rows,
    load_telemetry,
    mean,
    paired_by_seed,
    write_csv,
)
from grid_search_time_exponent import summarize


START_DAYS = (11, 13, 14, 15, 16, 17, 19)


def worker_diagnostics(records):
    per_game = []
    for record in records:
        final = record["days"][-1]["a"]
        actions = final.get("cumulative_actions_issued_by_type", {})
        per_game.append(
            {
                "total_hires": float(final.get("cumulative_hires", 0)),
                "hire_spend": float(final.get("cumulative_hire_spend", 0)),
                "actions_available": float(final.get("cumulative_unit_actions_available", 0)),
                "actions_used": float(final.get("cumulative_unit_actions_used", 0)),
                "move_actions": float(actions.get("MOVE", 0)),
                "pass_actions": float(actions.get("PASS", 0)),
            }
        )
    return {
        f"{field}_mean": mean([row[field] for row in per_game])
        for field in per_game[0]
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=38000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--start-days", type=int, nargs="+", default=START_DAYS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/workers_v4_animal_phase_hire_start_train12"),
    )
    args = parser.parse_args()
    if 15 not in args.start_days or any(day < 0 for day in args.start_days):
        raise ValueError("Grid must include exact V9 control day 15")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for start_day in args.start_days:
        csv_path = args.output_dir / f"start_day_{start_day}.csv"
        telemetry_path = args.output_dir / f"start_day_{start_day}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v9",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=telemetry_path,
                workers=args.workers,
                seed_start=args.seed_start,
                animal_phase_hire_floor=5,
                animal_phase_hire_min_day=start_day,
            )
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            source = "reused"

        result = summarize(float(start_day), rows, 0, source=source)
        result.pop("time_exponent")
        result["animal_phase_hire_min_day"] = start_day
        result.update(worker_diagnostics(telemetry))
        result.update(animal_diagnostics(telemetry))
        results.append(result)
        if start_day == 15 and any(
            value != 0 for value in paired_by_seed(rows).values()
        ):
            raise RuntimeError("Day 15 failed exact V9 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    for result in results:
        print(
            f"day={result['animal_phase_hire_min_day']}: "
            f"mean=${result['paired_margin_mean']:+,.2f}, "
            f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
            f"median=${result['paired_margin_median']:+,.2f}, "
            f"LCB95=${result['lcb95']:+,.2f}, "
            f"signs={result['positive_seeds']}/"
            f"{result['negative_seeds']}/{result['neutral_seeds']}, "
            f"hires={result['total_hires_mean']:.2f}, "
            f"milk=${result['milk_revenue_mean']:,.2f}, "
            f"wheat=${result['wheat_product_spend_mean']:,.2f}, "
            f"moves={result['move_actions_mean']:.2f}"
        )


if __name__ == "__main__":
    main()
