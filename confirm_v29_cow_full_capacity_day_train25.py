"""Animals V23: confirm V29-aware Cow full-capacity day 12 on TRAIN25."""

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


TARGET = 12
LOCKED_HASH = "D261ED53DDBC6E3DFC0C8DD5C896C9A1408EAA588FE000F1AFEB266A981C6CE2"
EXPECTED = (3569.5833333333335, 3627.6, 4026.0, 2737.8915965344186, 12, 0, 0)
FIELDS = (
    "paired_margin_mean", "paired_trimmed_mean", "paired_margin_median",
    "lcb95", "positive_seeds", "negative_seeds", "neutral_seeds",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/animals_v23_v29_cow_full_day_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v23_v29_cow_full_day_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    old_path = args.reuse_dir / "full_capacity_day_12.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked full-capacity-day-12 TRAIN12")
    verify_slice(old, 188000, 12, "full-capacity day 12 TRAIN12")
    check = summarize(float(TARGET), old, 0)
    for field, expected in zip(FIELDS, EXPECTED):
        actual = check[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")
        elif actual != expected:
            raise ValueError(f"Locked TRAIN12 mismatch for {field}")

    new_path = args.output_dir / "full_capacity_day_12_seeds_188012_188024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        new = benchmark(
            agent_a=agent, agent_b="baseline_v29", num_seeds=13,
            csv_filename=new_path, workers=args.workers, seed_start=188012,
            cow_full_capacity_day=TARGET, telemetry_filename=None,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(new, 188012, 13, "full-capacity day 12 TRAIN extension")
    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 188000, 25, "full-capacity day 12 TRAIN25")
    output_path = args.output_dir / "full_capacity_day_12_train25.csv"
    write_csv(output_path, full)
    result = summarize(float(TARGET), full, elapsed)
    result.pop("time_exponent")
    result["cow_full_capacity_day"] = TARGET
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
        f"day=12: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, passed={result['passed']}, "
        f"sha256={result['combined_sha256']}"
    )


if __name__ == "__main__":
    main()
