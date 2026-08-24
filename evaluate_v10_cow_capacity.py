"""Evaluate the locked Animals V8 MAX_COWS=10 policy on Validation/Holdout."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


STAGES = {
    "validation": (48000, 50, Path("benchmarks/animals_v8_validation")),
    "holdout": (49000, 100, Path("benchmarks/animals_v8_holdout")),
}


def passed(result):
    return (
        result["lcb95"] > 0
        and result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
        and result["win_rate"] > 0.5
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    seed_start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.stage == "holdout":
        gate = Path("benchmarks/animals_v8_validation/summary.json")
        if not gate.is_file() or not json.loads(gate.read_text(encoding="utf-8"))["passed"]:
            raise RuntimeError("Animals V8 Validation has not passed")

    csv_path = output_dir / "max_cows_10.csv"
    rows = load_rows(csv_path)
    if rows is None:
        started = time.perf_counter()
        rows = benchmark(
            agent_a=agent,
            agent_b="baseline_v10",
            num_seeds=seeds,
            csv_filename=csv_path,
            workers=args.workers,
            seed_start=seed_start,
            max_cows=10,
            telemetry_filename=None,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(rows, seed_start, seeds, f"Animals V8 {args.stage}")
    result = summarize(10.0, rows, elapsed)
    result.pop("time_exponent")
    result["max_cows"] = 10
    result["stage"] = args.stage
    result["passed"] = passed(result)
    write_csv(output_dir / "summary.csv", [result])
    (output_dir / "summary.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"{args.stage}: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, winrate={result['win_rate']:.2%}, "
        f"passed={result['passed']}"
    )


if __name__ == "__main__":
    main()
