"""Opening V2: extend locked early-hire floor 2 to TRAIN25."""

import argparse
import hashlib
import json
import math
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_melon_phase_hire_floor_train25 import load_base_rows, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


TARGET = 2
LOCKED_HASH = "6A16332FBF4F66915CE99C111E4260DAFC5C270EA74E7E8ECBB94ECBBACE2331"
EXPECTED = (1156.0, 289.65, 464.0, -1241.4799014154237, 9, 3, 0)
FIELDS = (
    "paired_margin_mean", "paired_trimmed_mean", "paired_margin_median",
    "lcb95", "positive_seeds", "negative_seeds", "neutral_seeds",
)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--reuse-dir", type=Path,
                        default=Path("benchmarks/opening_v2_early_hire_floor_train12"))
    parser.add_argument("--output-dir", type=Path,
                        default=Path("benchmarks/opening_v2_early_hire_floor_train25"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    old_path = args.reuse_dir / "floor_2.csv"
    old = load_base_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked Opening V2 floor-2 TRAIN12")
    verify_slice(old, 95000, 12, "Opening V2 floor 2 TRAIN12")
    check = summarize(float(TARGET), old, 0.0)
    for field, expected in zip(FIELDS, EXPECTED):
        actual = check[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")
        elif actual != expected:
            raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")

    new_path = args.output_dir / "floor_2_seeds_95012_95024.csv"
    new = load_base_rows(new_path)
    if new is None:
        started = time.perf_counter()
        rows = benchmark(
            agent_a=agent, agent_b="baseline_v16", num_seeds=13,
            csv_filename=new_path, workers=args.workers, seed_start=95012,
            early_hire_floor=TARGET,
        )
        new = load_base_rows(new_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(new, 95012, 13, "Opening V2 floor 2 extension")
    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 95000, 25, "Opening V2 floor 2 TRAIN25")
    write_csv(args.output_dir / "floor_2_train25.csv", full)
    result = summarize(float(TARGET), full, elapsed)
    result.pop("time_exponent")
    result["early_hire_floor"] = TARGET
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
        f"floor=2: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, passed={result['passed']}"
    )


if __name__ == "__main__":
    main()
