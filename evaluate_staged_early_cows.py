"""Locked Animals V10 Validation/Holdout evaluator for early Cow capacity 8."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V11_SHA256 = (
    "71764DD53543990F18107E55E734A0C5AF07A430D59D28A1D4D00A0031AF6C39"
)
SELECTED_EARLY_COW_CAPACITY = 8
STAGES = {
    "validation": (60000, 50, Path("benchmarks/animals_v10_validation")),
    "holdout": (61000, 100, Path("benchmarks/animals_v10_holdout")),
}


def passed(result):
    criteria = {
        "lcb95_positive": result["lcb95"] > 0,
        "paired_mean_positive": result["paired_margin_mean"] > 0,
        "paired_trimmed_mean_positive": result["paired_trimmed_mean"] > 0,
        "paired_median_positive": result["paired_margin_median"] > 0,
        "positive_seeds_exceed_negative": (
            result["positive_seeds"] > result["negative_seeds"]
        ),
        "win_rate_above_50pct": result["win_rate"] > 0.5,
    }
    return all(criteria.values()), criteria


def verify_locked_inputs(stage):
    selection_path = Path(
        "benchmarks/animals_v10_staged_early_cows_train25/selection.json"
    )
    if not selection_path.is_file():
        raise RuntimeError("Animals V10 TRAIN25 selection is missing")
    selection = json.loads(selection_path.read_text(encoding="utf-8"))
    if selection.get("selected_early_cow_capacity") != SELECTED_EARLY_COW_CAPACITY:
        raise RuntimeError("Animals V10 selected capacity is not locked at 8")

    if sha256(Path("baselines/baseline_v11.py")) != BASELINE_V11_SHA256:
        raise RuntimeError("Frozen Baseline V11 hash mismatch")

    if stage == "holdout":
        gate = Path("benchmarks/animals_v10_validation/summary.json")
        if not gate.is_file() or not json.loads(
            gate.read_text(encoding="utf-8")
        ).get("passed"):
            raise RuntimeError("Animals V10 Validation has not passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    verify_locked_inputs(args.stage)

    seed_start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "early_cow_capacity_8.csv"
    rows = load_rows(csv_path)
    if rows is None:
        started = time.perf_counter()
        rows = benchmark(
            agent_a=agent,
            agent_b="baseline_v11",
            num_seeds=seeds,
            csv_filename=csv_path,
            workers=args.workers,
            seed_start=seed_start,
            early_cow_capacity=SELECTED_EARLY_COW_CAPACITY,
            cow_branch_min_day=6,
            telemetry_filename=None,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0

    verify_slice(rows, seed_start, seeds, f"Animals V10 {args.stage}")
    result = summarize(float(SELECTED_EARLY_COW_CAPACITY), rows, elapsed)
    result.pop("time_exponent")
    result["early_cow_capacity"] = SELECTED_EARLY_COW_CAPACITY
    result["cow_branch_min_day"] = 6
    result["stage"] = args.stage
    result["passed"], result["criteria"] = passed(result)
    write_csv(
        output_dir / "summary.csv",
        [{k: v for k, v in result.items() if k != "criteria"}],
    )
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
