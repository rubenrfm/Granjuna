"""Animals V25: re-optimize the early Cow stage for V31's 16-Cow herd."""

import argparse
import json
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
from grid_search_melon_score_weight import crop_diagnostics
from grid_search_time_exponent import summarize


BASELINE_V31_SHA256 = (
    "4DC04D9B6C8CB6E027ADEA228B7BCE8547E15C871B64E76A7D85F9DDA2A5863A"
)
CAPACITIES = (4, 6, 7, 8, 9, 10, 12, 14, 16)
CONTROL = 8


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=215000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--capacities", type=int, nargs="+", default=CAPACITIES)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v25_v31_early_cows_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.capacities or any(
        value < 0 or value > 16 for value in args.capacities
    ):
        raise ValueError("Grid must include exact V31 control 8 and stay in 0..16")
    if sha256(Path("baselines/baseline_v31.py")) != BASELINE_V31_SHA256:
        raise RuntimeError("Frozen Baseline V31 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for capacity in args.capacities:
        csv_path = args.output_dir / f"early_cows_{capacity}.csv"
        telemetry_path = args.output_dir / f"early_cows_{capacity}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            rows = benchmark(
                agent_a=agent, agent_b="baseline_v31", num_seeds=args.seeds,
                csv_filename=csv_path, telemetry_filename=telemetry_path,
                workers=args.workers, seed_start=args.seed_start,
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
        result["passed_train_filter"] = (
            capacity != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if capacity == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Early capacity 8 failed exact V31 reproduction")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Animals V25 V31 early Cow capacity",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed capacity needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Resolve immediate neighbors before TRAIN25."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for row in results:
        print(
            f"early={row['early_cow_capacity']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, bought/live="
            f"{row['cow_bought_mean']:.2f}/{row['max_live_cows_mean']:.2f}, "
            f"first/live-day={row['first_purchase_day_mean']:.2f}/"
            f"{row['first_live_day_mean']:.2f}, milk=${row['milk_revenue_mean']:,.0f}, "
            f"melon=${row['revenue_melon_mean']:,.0f}, passed="
            f"{row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
