"""Animals V29: tune Fertilizer collection task priority under frozen V32."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import sha256
from grid_search_late_cows import (
    animal_diagnostics,
    load_rows,
    load_telemetry,
    paired_by_seed,
    write_csv,
)
from grid_search_time_exponent import summarize


BASELINE_V32_SHA256 = (
    "D2D6324515BD1C0584CDD9AE2E399D647258B89A7D669268267BC7E229563AC5"
)
PRIORITIES = (300, 400, 450, 500, 550, 600, 650, 700, 800)
CONTROL = 500


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=230000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--priorities", type=int, nargs="+", default=PRIORITIES)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v29_v32_fertilizer_collection_priority_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.priorities or any(value < 0 for value in args.priorities):
        raise ValueError("Grid must include exact V32 control priority 500")
    if sha256(Path("baselines/baseline_v32.py")) != BASELINE_V32_SHA256:
        raise RuntimeError("Frozen Baseline V32 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for priority in args.priorities:
        csv_path = args.output_dir / f"priority_{priority}.csv"
        telemetry_path = args.output_dir / f"priority_{priority}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            started = time.perf_counter()
            rows = benchmark(
                agent_a=agent, agent_b="baseline_v32", num_seeds=args.seeds,
                csv_filename=csv_path, telemetry_filename=telemetry_path,
                workers=args.workers, seed_start=args.seed_start,
                fertilizer_collection_priority=priority,
            )
            elapsed = time.perf_counter() - started
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(float(priority), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["fertilizer_collection_priority"] = priority
        result.update(animal_diagnostics(telemetry))
        result["passed_train_filter"] = (
            priority != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if priority == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Priority 500 failed exact V32 reproduction")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Animals V29 V32 Fertilizer collection priority",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed priority needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Resolve immediate neighbors or a boundary before TRAIN25."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for row in results:
        print(
            f"priority={row['fertilizer_collection_priority']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, fertilizer="
            f"{row['fertilizer_harvested_mean']:.1f}/"
            f"${row['fertilizer_revenue_mean']:,.0f}, actions="
            f"{row['fertilizer_actions_mean']:.1f}, MOVE="
            f"{row['move_actions_mean']:.1f}, Milk="
            f"${row['milk_revenue_mean']:,.0f}, "
            f"passed={row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
