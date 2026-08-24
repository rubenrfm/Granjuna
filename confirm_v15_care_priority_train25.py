"""Animals V18: confirm CARE priority 600 on remaining TRAIN seeds."""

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


TARGET = 600
LOCKED_HASH = "30A3476E9F82E9117F9B85C89C06EDAE820C7BE955CB25A9786FFBD6FFF9AAF1"
EXPECTED = (1335.3333333333333, 187.75, 363.5, -2037.8439229892153, 7, 5, 0)
FIELDS = (
    "paired_margin_mean", "paired_trimmed_mean", "paired_margin_median",
    "lcb95", "positive_seeds", "negative_seeds", "neutral_seeds",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/animals_v18_v15_care_priority_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v18_v15_care_priority_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    old_path = args.reuse_dir / "care_priority_600.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked CARE=600 TRAIN12")
    verify_slice(old, 89000, 12, "CARE 600 TRAIN12")
    check = summarize(float(TARGET), old, 0)
    for field, expected in zip(FIELDS, EXPECTED):
        actual = check[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")
        elif actual != expected:
            raise ValueError(f"Locked TRAIN12 mismatch for {field}")

    new_path = args.output_dir / "care_priority_600_seeds_89012_89024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        new = benchmark(
            agent_a=agent,
            agent_b="baseline_v15",
            num_seeds=13,
            csv_filename=new_path,
            workers=args.workers,
            seed_start=89012,
            care_priority=TARGET,
            telemetry_filename=None,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(new, 89012, 13, "CARE 600 TRAIN extension")
    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 89000, 25, "CARE 600 TRAIN25")
    write_csv(args.output_dir / "care_priority_600_train25.csv", full)
    result = summarize(float(TARGET), full, elapsed)
    result.pop("time_exponent")
    result["care_priority"] = TARGET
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
        f"CARE=600: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, passed={result['passed']}"
    )


if __name__ == "__main__":
    main()
