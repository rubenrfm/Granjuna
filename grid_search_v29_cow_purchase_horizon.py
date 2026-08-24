"""Animals V22: V29-aware minimum days-left for Cow purchases."""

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
from grid_search_time_exponent import summarize


BASELINE_V29_SHA256 = (
    "D6BFD907FE68DC5E12567D3422C38D954EC3CAD8F7D1A403C756CD8965560F43"
)
HORIZONS = (7, 8, 9, 10, 11, 12, 13, 15)
CONTROL = 9


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=185000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--horizons", type=int, nargs="+", default=HORIZONS)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v22_v29_cow_purchase_horizon_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.horizons or any(value < 0 for value in args.horizons):
        raise ValueError("Grid must include exact V29 control horizon 9")
    if sha256(Path("baselines/baseline_v29.py")) != BASELINE_V29_SHA256:
        raise RuntimeError("Frozen Baseline V29 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for horizon in args.horizons:
        csv_path = args.output_dir / f"min_left_{horizon}.csv"
        telemetry_path = args.output_dir / f"min_left_{horizon}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            rows = benchmark(
                agent_a=agent, agent_b="baseline_v29", num_seeds=args.seeds,
                csv_filename=csv_path, telemetry_filename=telemetry_path,
                workers=args.workers, seed_start=args.seed_start,
                cow_min_days_left_to_buy=horizon,
            )
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            source = "reused"
        result = summarize(float(horizon), rows, 0, source=source)
        result.pop("time_exponent")
        result["cow_min_days_left_to_buy"] = horizon
        result.update(animal_diagnostics(telemetry))
        result["passed_train_filter"] = (
            horizon != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if horizon == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Horizon 9 failed exact V29 reproduction")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Animals V22 V29-aware Cow purchase horizon",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed horizon needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Resolve immediate neighbors before TRAIN25."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for row in results:
        print(
            f"left={row['cow_min_days_left_to_buy']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, bought/live="
            f"{row['cow_bought_mean']:.2f}/{row['max_live_cows_mean']:.2f}, "
            f"milk=${row['milk_revenue_mean']:,.0f}, "
            f"wheat=${row['wheat_product_spend_mean']:,.0f}, "
            f"passed={row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
