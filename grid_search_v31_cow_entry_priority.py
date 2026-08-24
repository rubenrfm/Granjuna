"""Animals V27: re-optimize Cow logistics priority under frozen V31."""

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


BASELINE_V31_SHA256 = (
    "4DC04D9B6C8CB6E027ADEA228B7BCE8547E15C871B64E76A7D85F9DDA2A5863A"
)
PRIORITIES = (900, 950, 1000, 1050, 1100, 1150, 1200)
CONTROL = 1050


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=221000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--priorities", type=int, nargs="+", default=PRIORITIES)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v27_v31_cow_entry_priority_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.priorities or any(value < 0 for value in args.priorities):
        raise ValueError("Grid must include exact V31 control priority 1050")
    if sha256(Path("baselines/baseline_v31.py")) != BASELINE_V31_SHA256:
        raise RuntimeError("Frozen Baseline V31 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for priority in args.priorities:
        csv_path = args.output_dir / f"priority_{priority}.csv"
        telemetry_path = args.output_dir / f"priority_{priority}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            rows = benchmark(
                agent_a=agent, agent_b="baseline_v31", num_seeds=args.seeds,
                csv_filename=csv_path, telemetry_filename=telemetry_path,
                workers=args.workers, seed_start=args.seed_start,
                cow_entry_priority=priority,
            )
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            source = "reused"

        result = summarize(float(priority), rows, 0, source=source)
        result.pop("time_exponent")
        result["cow_entry_priority"] = priority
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
            raise RuntimeError("Priority 1050 failed exact V31 reproduction")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Animals V27 V31 Cow entry priority",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed priority needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Resolve immediate neighbors before TRAIN25."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for row in results:
        print(
            f"priority={row['cow_entry_priority']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, first-live="
            f"{row['first_live_day_mean']:.2f}, bought/live="
            f"{row['cow_bought_mean']:.2f}/{row['max_live_cows_mean']:.2f}, "
            f"milk=${row['milk_revenue_mean']:,.0f}, wheat="
            f"${row['wheat_product_spend_mean']:,.0f}, passed="
            f"{row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
