"""Economy V5: one-dimensional relative Melon score weight on frozen V11."""

import argparse
import statistics
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_late_cows import (
    load_rows,
    load_telemetry,
    paired_by_seed,
    write_csv,
)
from grid_search_time_exponent import summarize


WEIGHTS = (0.60, 0.80, 0.90, 1.00, 1.10, 1.25, 1.50)
CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")


def mean(values):
    return statistics.fmean(values) if values else 0.0


def crop_diagnostics(records):
    snapshots = [record["days"][-1]["a"] for record in records]
    result = {}
    for crop in CROPS:
        low = crop.lower()
        result[f"planted_{low}_mean"] = mean(
            [float(row.get(f"cumulative_planted_{low}", 0)) for row in snapshots]
        )
        result[f"revenue_{low}_mean"] = mean(
            [
                float(row.get("cumulative_revenue_by_product", {}).get(crop, 0))
                for row in snapshots
            ]
        )
    for field in ("cumulative_seed_spend", "productive_tiles", "money"):
        result[f"{field}_mean"] = mean(
            [float(row.get(field, 0)) for row in snapshots]
        )
    return result


def label(weight):
    return f"{weight:.2f}".replace(".", "p")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=53000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--weights", type=float, nargs="+", default=WEIGHTS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/economy_v5_melon_weight_train12"),
    )
    args = parser.parse_args()
    if 1.0 not in args.weights or any(weight <= 0 for weight in args.weights):
        raise ValueError("Grid must include exact V11 control weight 1.0")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for weight in args.weights:
        csv_path = args.output_dir / f"weight_{label(weight)}.csv"
        telemetry_path = args.output_dir / f"weight_{label(weight)}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v11",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=telemetry_path,
                workers=args.workers,
                seed_start=args.seed_start,
                melon_score_weight=weight,
            )
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            source = "reused"

        result = summarize(weight, rows, 0, source=source)
        result["melon_score_weight"] = result.pop("time_exponent")
        result.update(crop_diagnostics(telemetry))
        results.append(result)
        if weight == 1.0 and any(value != 0 for value in paired_by_seed(rows).values()):
            raise RuntimeError("Weight 1.0 failed exact V11 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    for row in results:
        print(
            f"weight={row['melon_score_weight']:.2f}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, planted W/M="
            f"{row['planted_wheat_mean']:.2f}/{row['planted_melon_mean']:.2f}, "
            f"revenue W/M=${row['revenue_wheat_mean']:,.0f}/"
            f"${row['revenue_melon_mean']:,.0f}"
        )


if __name__ == "__main__":
    main()
