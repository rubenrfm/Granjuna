"""Market V17: confirm Fertilizer sale reserve 0 on V31 TRAIN25."""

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


TARGET = 0
LOCKED_HASH = "B6D21D4C911760356372A41F95D96A1310C1747EFFD3F308028AF6B9764547CC"
EXPECTED = (232.29166666666666, 212.4, 211.0, 192.84254742632893, 12, 0, 0)
FIELDS = (
    "paired_margin_mean", "paired_trimmed_mean", "paired_margin_median",
    "lcb95", "positive_seeds", "negative_seeds", "neutral_seeds",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/market_v17_v31_fertilizer_sell_reserve_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v17_v31_fertilizer_sell_reserve_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    old_path = args.reuse_dir / "reserve_0.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked reserve-0 TRAIN12")
    verify_slice(old, 227000, 12, "reserve 0 TRAIN12")
    check = summarize(float(TARGET), old, 0)
    for field, expected in zip(FIELDS, EXPECTED):
        actual = check[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"Locked TRAIN12 mismatch for {field}: {actual}")
        elif actual != expected:
            raise ValueError(f"Locked TRAIN12 mismatch for {field}")

    new_path = args.output_dir / "reserve_0_seeds_227012_227024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v31", num_seeds=13,
            csv_filename=new_path, workers=args.workers, seed_start=227012,
            fertilizer_sell_reserve=TARGET,
        )
        new = load_rows(new_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(new, 227012, 13, "reserve 0 TRAIN extension")
    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 227000, 25, "reserve 0 TRAIN25")
    output_path = args.output_dir / "reserve_0_train25.csv"
    write_csv(output_path, full)
    result = summarize(float(TARGET), full, elapsed)
    result.pop("time_exponent")
    result["fertilizer_sell_reserve"] = TARGET
    result["combined_sha256"] = sha256(output_path)
    result["passed"] = (
        result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
    )
    write_csv(args.output_dir / "ranking.csv", [result])
    (args.output_dir / "selection.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8",
    )
    print(
        f"reserve=0: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, passed={result['passed']}, "
        f"sha256={result['combined_sha256']}"
    )


if __name__ == "__main__":
    main()
