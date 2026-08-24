"""Market V17: tune the otherwise-unused Fertilizer sale reserve under V31."""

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


BASELINE_V31_SHA256 = (
    "4DC04D9B6C8CB6E027ADEA228B7BCE8547E15C871B64E76A7D85F9DDA2A5863A"
)
RESERVES = (0, 1, 2, 3, 4, 6, 9)
CONTROL = 3


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=227000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--reserves", type=int, nargs="+", default=RESERVES)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v17_v31_fertilizer_sell_reserve_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.reserves or any(value < 0 for value in args.reserves):
        raise ValueError("Grid must include exact V31 control reserve 3")
    if sha256(Path("baselines/baseline_v31.py")) != BASELINE_V31_SHA256:
        raise RuntimeError("Frozen Baseline V31 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for reserve in args.reserves:
        csv_path = args.output_dir / f"reserve_{reserve}.csv"
        telemetry_path = args.output_dir / f"reserve_{reserve}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            started = time.perf_counter()
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v31",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=telemetry_path,
                workers=args.workers,
                seed_start=args.seed_start,
                fertilizer_sell_reserve=reserve,
            )
            elapsed = time.perf_counter() - started
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(float(reserve), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["fertilizer_sell_reserve"] = reserve
        result.update(animal_diagnostics(telemetry))
        result["passed_train_filter"] = (
            reserve != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if reserve == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Reserve 3 failed exact V31 reproduction")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Market V17 V31 Fertilizer sell reserve",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed reserve needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Resolve immediate neighbors or an upper boundary "
                "before TRAIN25."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for row in results:
        print(
            f"reserve={row['fertilizer_sell_reserve']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, fertilizer="
            f"{row['fertilizer_harvested_mean']:.1f}/"
            f"${row['fertilizer_revenue_mean']:,.0f}, "
            f"Milk=${row['milk_revenue_mean']:,.0f}, "
            f"passed={row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
