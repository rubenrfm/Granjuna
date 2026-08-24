"""Workers V11: confirm V30 late-floor start day 13 on TRAIN25."""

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


TARGET = 13
LOCKED_HASH = "B2E64B7A6BB2DA27A3CCD9681924008A41807CD195DDCA7539E49CF1502FBFC1"
EXPECTED = (560.5416666666666, 694.3, 1085.25, -344.4777854479322, 9, 3, 0)
FIELDS = (
    "paired_margin_mean", "paired_trimmed_mean", "paired_margin_median",
    "lcb95", "positive_seeds", "negative_seeds", "neutral_seeds",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/workers_v11_v30_late_hire_start_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/workers_v11_v30_late_hire_start_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    old_path = args.reuse_dir / "start_day_13.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked start-day-13 TRAIN12")
    verify_slice(old, 191000, 12, "start day 13 TRAIN12")
    check = summarize(float(TARGET), old, 0)
    for field, expected in zip(FIELDS, EXPECTED):
        actual = check[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")
        elif actual != expected:
            raise ValueError(f"Locked TRAIN12 mismatch for {field}")

    new_path = args.output_dir / "start_day_13_seeds_191012_191024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v30", num_seeds=13,
            csv_filename=new_path, workers=args.workers, seed_start=191012,
            animal_phase_hire_floor=8, animal_phase_hire_min_day=TARGET,
            animal_phase_hire_max_day=27, telemetry_filename=None,
        )
        new = load_rows(new_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(new, 191012, 13, "start day 13 TRAIN extension")
    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 191000, 25, "start day 13 TRAIN25")
    output_path = args.output_dir / "start_day_13_train25.csv"
    write_csv(output_path, full)
    result = summarize(float(TARGET), full, elapsed)
    result.pop("time_exponent")
    result["animal_phase_hire_min_day"] = TARGET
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
        f"start=13: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, passed={result['passed']}, "
        f"sha256={result['combined_sha256']}"
    )


if __name__ == "__main__":
    main()
