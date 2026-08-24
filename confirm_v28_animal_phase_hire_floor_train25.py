"""Workers V10: confirm V28-aware late hire floor 8 on full TRAIN25."""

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
LOCKED_HASH = "C3866E7DEE61261DA28AC30A8C944D669F96CD15290780F9677B49DEBB20EE5C"
EXPECTED = (1473.2916666666667, 1367.95, 725.75, 512.8396949036932, 10, 2, 0)
FIELDS = (
    "paired_margin_mean", "paired_trimmed_mean", "paired_margin_median",
    "lcb95", "positive_seeds", "negative_seeds", "neutral_seeds",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/workers_v10_v28_animal_floor_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/workers_v10_v28_animal_floor_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    old_path = args.reuse_dir / "floor_8.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked floor-8 TRAIN12")
    verify_slice(old, 176000, 12, "floor 8 TRAIN12")
    check = summarize(float(TARGET), old, 0)
    for field, expected in zip(FIELDS, EXPECTED):
        actual = check[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")
        elif actual != expected:
            raise ValueError(f"Locked TRAIN12 mismatch for {field}")

    new_path = args.output_dir / "floor_8_seeds_176012_176024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        new = benchmark(
            agent_a=agent,
            agent_b="baseline_v28",
            num_seeds=13,
            csv_filename=new_path,
            workers=args.workers,
            seed_start=176012,
            animal_phase_hire_floor=TARGET,
            telemetry_filename=None,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(new, 176012, 13, "floor 8 TRAIN extension")
    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 176000, 25, "floor 8 TRAIN25")
    output_path = args.output_dir / "floor_8_train25.csv"
    write_csv(output_path, full)
    result = summarize(float(TARGET), full, elapsed)
    result.pop("time_exponent")
    result["animal_phase_hire_floor"] = TARGET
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
        f"floor=8: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, passed={result['passed']}, "
        f"sha256={result['combined_sha256']}"
    )


if __name__ == "__main__":
    main()
