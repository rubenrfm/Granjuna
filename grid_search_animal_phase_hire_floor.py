"""Workers V3: late hire floor for V8's seven-Cow animal phase."""

from __future__ import annotations

import argparse
import statistics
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


FLOORS = (1, 4, 5, 6, 7, 8)
ANIMAL_PHASE_START_DAY = 15


def late_worker_diagnostics(records):
    per_game = []
    for record in records:
        final = record["days"][-1]["a"]
        hires_by_day = final.get("hires_by_day", {})
        available_by_day = final.get("actions_available_by_day", {})
        used_by_day = final.get("actions_used_by_day", {})
        types_by_day = final.get("actions_issued_by_type_by_day", {})

        late_days = {
            str(day)
            for day in range(ANIMAL_PHASE_START_DAY, 30)
        }
        late_available = sum(
            float(value)
            for day, value in available_by_day.items()
            if day in late_days
        )
        late_used = sum(
            float(value)
            for day, value in used_by_day.items()
            if day in late_days
        )

        def late_actions(action_type):
            return sum(
                float(actions.get(action_type, 0))
                for day, actions in types_by_day.items()
                if day in late_days
            )

        per_game.append(
            {
                "late_hires": sum(
                    float(value)
                    for day, value in hires_by_day.items()
                    if day in late_days
                ),
                "total_hires": float(final.get("cumulative_hires", 0)),
                "hire_spend": float(final.get("cumulative_hire_spend", 0)),
                "late_actions_available": late_available,
                "late_actions_used": late_used,
                "late_action_utilization": (
                    late_used / late_available if late_available else 0.0
                ),
                "late_feed": late_actions("FEED"),
                "late_care": late_actions("CARE"),
                "late_harvest": late_actions("HARVEST"),
                "late_fertilizer": late_actions("COLLECT_FERTILIZER"),
                "late_move": late_actions("MOVE"),
                "late_pass": late_actions("PASS"),
            }
        )

    fields = per_game[0]
    return {
        f"{field}_mean": mean([row[field] for row in per_game])
        for field in fields
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=35000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--floors", type=int, nargs="+", default=FLOORS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/workers_v3_animal_phase_hire_floor_train12"),
    )
    args = parser.parse_args()
    if 1 not in args.floors or any(floor < 1 for floor in args.floors):
        raise ValueError("Grid must include exact V8 control floor 1")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for floor in args.floors:
        csv_path = args.output_dir / f"floor_{floor}.csv"
        telemetry_path = args.output_dir / f"floor_{floor}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(
            telemetry_path,
            args.seed_start,
            args.seeds,
        )
        if rows is None or telemetry is None:
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v8",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=telemetry_path,
                workers=args.workers,
                seed_start=args.seed_start,
                animal_phase_hire_floor=floor,
            )
            telemetry = load_telemetry(
                telemetry_path,
                args.seed_start,
                args.seeds,
            )
            source = "executed"
        else:
            source = "reused"

        result = summarize(float(floor), rows, 0, source=source)
        result.pop("time_exponent")
        result["animal_phase_hire_floor"] = floor
        result.update(late_worker_diagnostics(telemetry))
        result.update(animal_diagnostics(telemetry))
        results.append(result)

        if floor == 1 and any(
            value != 0 for value in paired_by_seed(rows).values()
        ):
            raise RuntimeError("Floor 1 failed exact V8 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    for result in results:
        print(
            f"floor={result['animal_phase_hire_floor']}: "
            f"mean=${result['paired_margin_mean']:+,.2f}, "
            f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
            f"median=${result['paired_margin_median']:+,.2f}, "
            f"LCB95=${result['lcb95']:+,.2f}, "
            f"signs={result['positive_seeds']}/"
            f"{result['negative_seeds']}/{result['neutral_seeds']}, "
            f"late hires={result['late_hires_mean']:.2f}, "
            f"late utilization={result['late_action_utilization_mean']:.3f}, "
            f"milk=${result['milk_revenue_mean']:,.2f}, "
            f"wheat=${result['wheat_product_spend_mean']:,.2f}"
        )


if __name__ == "__main__":
    main()
