"""Animals V9: confirm Cow entry day 6 on remaining TRAIN seeds."""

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


LOCKED_HASH = "38C27C94AE96B534A17A8E1556F8368FBCBB29B3B22F698860D4F5EDEDEA0E98"
EXPECTED = (4527.041666666667, 4455.6, 3997.25, 3722.6130372601556, 12, 0, 0)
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
        default=Path("benchmarks/animals_v9_v11_cow_entry_day_train12"),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/animals_v9_v11_cow_entry_day_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    old_path = args.reuse_dir / "cow_day_6.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked Cow-day-6 TRAIN12")
    verify_slice(old, 56000, 12, "Cow day 6 TRAIN12")
    check = summarize(6.0, old, 0)
    for field, expected in zip(FIELDS, EXPECTED):
        actual = check[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"Locked TRAIN12 mismatch for {field}")
        elif actual != expected:
            raise ValueError(f"Locked TRAIN12 mismatch for {field}")

    new_path = args.output_dir / "cow_day_6_seeds_56012_56024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        new = benchmark(
            agent_a=agent,
            agent_b="baseline_v11",
            num_seeds=13,
            csv_filename=new_path,
            workers=args.workers,
            seed_start=56012,
            cow_branch_min_day=6,
            telemetry_filename=None,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(new, 56012, 13, "Cow day 6 TRAIN extension")

    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 56000, 25, "Cow day 6 TRAIN25")
    write_csv(args.output_dir / "cow_day_6_train25.csv", full)
    result = summarize(6.0, full, elapsed)
    result.pop("time_exponent")
    result["cow_branch_min_day"] = 6
    strong = (
        result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
        and result["lcb95"] > 0
    )
    result["passed"] = strong
    write_csv(args.output_dir / "ranking.csv", [result])
    (args.output_dir / "selection.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"day=6: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, passed={strong}"
    )


if __name__ == "__main__":
    main()
