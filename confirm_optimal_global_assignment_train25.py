"""Scheduler V6: extend the locked exact-matching candidate to TRAIN25."""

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


BASELINE_V19_SHA256 = (
    "E5E2DEC4EF1998EB4DA7DC6E81D62E7B4C10860644400865A1A810ED2A865FC5"
)
LOCKED_HASH = "649DC3418B8F6B3D7AB16406E6B4391E91F66BE0A71FD2102F77F1590928202C"
EXPECTED = (
    3909.5833333333335, 1122.6, 985.75, -1823.6363398688832,
    11, 1, 0,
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
        default=Path("benchmarks/scheduler_v6_optimal_matching_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/scheduler_v6_optimal_matching_train25"),
    )
    args = parser.parse_args()
    if sha256(Path("baselines/baseline_v19.py")) != BASELINE_V19_SHA256:
        raise RuntimeError("Frozen Baseline V19 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    old_path = args.reuse_dir / "optimal_global_assignment.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked Scheduler V6 TRAIN12")
    verify_slice(old, 116000, 12, "Scheduler V6 TRAIN12")
    check = summarize(1.0, old, 0.0)
    for field, expected in zip(FIELDS, EXPECTED):
        actual = check[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")
        elif actual != expected:
            raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")

    new_path = args.output_dir / "optimal_seeds_116012_116024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v19", num_seeds=13,
            csv_filename=new_path, workers=args.workers, seed_start=116012,
            task_distance_penalty=30, task_on_target_bonus=150,
            global_greedy_assignment=True, optimal_global_assignment=True,
        )
        new = load_rows(new_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(new, 116012, 13, "Scheduler V6 TRAIN extension")
    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 116000, 25, "Scheduler V6 TRAIN25")
    write_csv(args.output_dir / "optimal_train25.csv", full)

    result = summarize(1.0, full, elapsed)
    result.pop("time_exponent")
    result["optimal_global_assignment"] = True
    result["passed"] = (
        result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
    )
    write_csv(args.output_dir / "summary.csv", [result])
    (args.output_dir / "selection.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"optimal=True: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, passed={result['passed']}"
    )


if __name__ == "__main__":
    main()
