"""Market V15: confirm V31 feed-purchase horizon 8 on TRAIN25."""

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


TARGET = 8
LOCKED_HASH = "F3E1371B3407A1BE4D41AE78E89CA026A7E32A45E7B64084025B742399A2809D"
EXPECTED = (470.75, 498.6, 530.5, 386.6120003515149, 12, 0, 0)
FIELDS = (
    "paired_margin_mean", "paired_trimmed_mean", "paired_margin_median",
    "lcb95", "positive_seeds", "negative_seeds", "neutral_seeds",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/market_v15_v31_feed_purchase_horizon_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v15_v31_feed_purchase_horizon_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    old_path = args.reuse_dir / "horizon_8.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked horizon-8 TRAIN12")
    verify_slice(old, 206000, 12, "horizon 8 TRAIN12")
    check = summarize(float(TARGET), old, 0)
    for field, expected in zip(FIELDS, EXPECTED):
        actual = check[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")
        elif actual != expected:
            raise ValueError(f"Locked TRAIN12 mismatch for {field}")

    new_path = args.output_dir / "horizon_8_seeds_206012_206024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v31", num_seeds=13,
            csv_filename=new_path, workers=args.workers, seed_start=206012,
            animal_feed_purchase_interval_hours=12,
            animal_feed_purchase_min_days_left=TARGET,
        )
        new = load_rows(new_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(new, 206012, 13, "horizon 8 TRAIN extension")
    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 206000, 25, "horizon 8 TRAIN25")
    output_path = args.output_dir / "horizon_8_train25.csv"
    write_csv(output_path, full)
    result = summarize(float(TARGET), full, elapsed)
    result.pop("time_exponent")
    result["animal_feed_purchase_min_days_left"] = TARGET
    result["combined_sha256"] = sha256(output_path)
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
        f"horizon=8: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, passed={result['passed']}, "
        f"sha256={result['combined_sha256']}"
    )


if __name__ == "__main__":
    main()
