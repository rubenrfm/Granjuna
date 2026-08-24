"""Animals V8: confirm MAX_COWS=10 on the remaining V10-aware TRAIN seeds."""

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


LOCKED_HASH = "054BDB2444E7DD800DDFB50A9CB22FA01620DE400016F503CA1602321474C7BC"
EXPECTED = (3617.2083333333335, 3884.35, 3869.0, 2535.848380094152, 11, 1, 0)
FIELDS = (
    "paired_margin_mean",
    "paired_trimmed_mean",
    "paired_margin_median",
    "lcb95",
    "positive_seeds",
    "negative_seeds",
    "neutral_seeds",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir",
        type=Path,
        default=Path("benchmarks/animals_v8_v10_cow_capacity_train12"),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/animals_v8_v10_cow_capacity_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    old_path = args.reuse_dir / "max_cows_10.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked MAX_COWS=10 TRAIN12")
    verify_slice(old, 47000, 12, "MAX_COWS=10 TRAIN12")
    check = summarize(10.0, old, 0)
    for field, expected in zip(FIELDS, EXPECTED):
        actual = check[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"Locked TRAIN12 mismatch for {field}")
        elif actual != expected:
            raise ValueError(f"Locked TRAIN12 mismatch for {field}")

    new_path = args.output_dir / "max_cows_10_seeds_47012_47024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        new = benchmark(
            agent_a=agent,
            agent_b="baseline_v10",
            num_seeds=13,
            csv_filename=new_path,
            workers=args.workers,
            seed_start=47012,
            max_cows=10,
            telemetry_filename=None,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(new, 47012, 13, "MAX_COWS=10 TRAIN extension")

    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 47000, 25, "MAX_COWS=10 TRAIN25")
    full_path = args.output_dir / "max_cows_10_train25.csv"
    write_csv(full_path, full)
    result = summarize(10.0, full, elapsed)
    result.pop("time_exponent")
    result["max_cows"] = 10
    strong = (
        result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
        and result["lcb95"] > 0
    )
    write_csv(args.output_dir / "ranking.csv", [result])
    (args.output_dir / "selection.json").write_text(
        json.dumps(
            {
                "selected_max_cows": 10 if strong else None,
                "reason": "strong_train25" if strong else "train25_filter_failed",
                **result,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(
        f"cows=10: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}; selected={10 if strong else None}"
    )


if __name__ == "__main__":
    main()
