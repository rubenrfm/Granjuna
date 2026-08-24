"""Scheduler V1: extend locked distance penalty 15 to full TRAIN25."""

import argparse
import json
import math
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


TARGET = 15
LOCKED_HASH = "0641490D3D9B743E9A003F78C3BBB3EFA1CD355D4D6C7679441E40CEF89505FF"
EXPECTED = (
    3239.9166666666665, 3305.1, 3711.75, 2086.972304199663,
    12, 0, 0,
)
FIELDS = (
    "paired_margin_mean", "paired_trimmed_mean", "paired_margin_median",
    "lcb95", "positive_seeds", "negative_seeds", "neutral_seeds",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/scheduler_v1_distance_penalty_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/scheduler_v1_distance_penalty_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    old_path = args.reuse_dir / "penalty_15.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked Scheduler V1 penalty-15 TRAIN12")
    verify_slice(old, 101000, 12, "Scheduler V1 penalty 15 TRAIN12")
    check = summarize(float(TARGET), old, 0.0)
    for field, expected in zip(FIELDS, EXPECTED):
        actual = check[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")
        elif actual != expected:
            raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")

    new_path = args.output_dir / "penalty_15_seeds_101012_101024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v16", num_seeds=13,
            csv_filename=new_path, workers=args.workers, seed_start=101012,
            task_distance_penalty=TARGET,
        )
        new = load_rows(new_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(new, 101012, 13, "Scheduler V1 penalty 15 extension")
    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 101000, 25, "Scheduler V1 penalty 15 TRAIN25")
    write_csv(args.output_dir / "penalty_15_train25.csv", full)

    result = summarize(float(TARGET), full, elapsed)
    result.pop("time_exponent")
    result["task_distance_penalty"] = TARGET
    result["passed"] = (
        result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
    )
    write_csv(args.output_dir / "ranking.csv", [result])
    (args.output_dir / "selection.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"penalty=15: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, passed={result['passed']}"
    )


if __name__ == "__main__":
    main()
