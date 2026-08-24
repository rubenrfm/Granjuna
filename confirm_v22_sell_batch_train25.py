"""Market V5: extend locked V22 batch-50 candidate to TRAIN25."""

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


BASELINE_V22_SHA256 = (
    "93013E969A497C7740A00989119061F7A94395A93DD41A332B1659E9B1057C93"
)
LOCKED_HASH = "AE757E08316BA667AA6E07DE597E7B7133DC807C4076613537DE2AC63E98A017"
EXPECTED = (2445.5, 2453.3, 2426.0, 2289.750476200932, 12, 0, 0)
FIELDS = (
    "paired_margin_mean", "paired_trimmed_mean", "paired_margin_median",
    "lcb95", "positive_seeds", "negative_seeds", "neutral_seeds",
)
TARGET = 50


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/market_v5_v22_sell_batch_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v5_v22_sell_batch_train25"),
    )
    args = parser.parse_args()
    if sha256(Path("baselines/baseline_v22.py")) != BASELINE_V22_SHA256:
        raise RuntimeError("Frozen Baseline V22 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    old_path = args.reuse_dir / "batch_50.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked Market V5 TRAIN12")
    verify_slice(old, 146000, 12, "Market V5 TRAIN12")
    check = summarize(float(TARGET), old, 0.0)
    for field, expected in zip(FIELDS, EXPECTED):
        actual = check[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")
        elif actual != expected:
            raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")

    new_path = args.output_dir / "batch_50_seeds_146012_146024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent,
            agent_b="baseline_v22",
            num_seeds=13,
            csv_filename=new_path,
            workers=args.workers,
            seed_start=146012,
            sell_interval_hours=1,
            sell_min_shed_total=10,
            sell_max_units_per_item=TARGET,
            task_distance_penalty=50,
            enable_fertilizer_application=False,
        )
        new = load_rows(new_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(new, 146012, 13, "Market V5 TRAIN extension")
    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 146000, 25, "Market V5 TRAIN25")
    write_csv(args.output_dir / "batch_50_train25.csv", full)

    result = summarize(float(TARGET), full, elapsed)
    result.pop("time_exponent")
    result["sell_max_units_per_item"] = TARGET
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
        f"batch=50: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, WR={result['win_rate']:.2%}, "
        f"passed={result['passed']}"
    )


if __name__ == "__main__":
    main()
