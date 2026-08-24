"""Locked Animals V12 Validation/Holdout evaluator for MAX_COWS=13."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V13_SHA256 = (
    "AE9F5262D341C5EF32FBE1810F801CE74581BDB687976414D108DD3C99C5CF53"
)
TARGET = 13
STAGES = {
    "validation": (66000, 50, Path("benchmarks/animals_v12_validation")),
    "holdout": (67000, 100, Path("benchmarks/animals_v12_holdout")),
}


def passed(result):
    criteria = {
        "lcb95_positive": result["lcb95"] > 0,
        "paired_mean_positive": result["paired_margin_mean"] > 0,
        "paired_trimmed_mean_positive": result["paired_trimmed_mean"] > 0,
        "paired_median_positive": result["paired_margin_median"] > 0,
        "positive_seeds_exceed_negative": result["positive_seeds"] > result["negative_seeds"],
        "win_rate_above_50pct": result["win_rate"] > 0.5,
    }
    return all(criteria.values()), criteria


def verify_locked_inputs(stage):
    gate = Path("benchmarks/animals_v12_v13_cow_capacity_train25/selection.json")
    if not gate.is_file():
        raise RuntimeError("Animals V12 TRAIN25 selection is missing")
    selected = json.loads(gate.read_text(encoding="utf-8"))
    if selected.get("selected_max_cows") != TARGET:
        raise RuntimeError("Animals V12 capacity 13 is not locked")
    if sha256(Path("baselines/baseline_v13.py")) != BASELINE_V13_SHA256:
        raise RuntimeError("Frozen Baseline V13 hash mismatch")
    if stage == "holdout":
        validation = Path("benchmarks/animals_v12_validation/summary.json")
        if not validation.is_file() or not json.loads(
            validation.read_text(encoding="utf-8")
        ).get("passed"):
            raise RuntimeError("Animals V12 Validation has not passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    verify_locked_inputs(args.stage)
    seed_start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "max_cows_13.csv"
    rows = load_rows(csv_path)
    if rows is None:
        started = time.perf_counter()
        rows = benchmark(
            agent_a=agent,
            agent_b="baseline_v13",
            num_seeds=seeds,
            csv_filename=csv_path,
            workers=args.workers,
            seed_start=seed_start,
            max_cows=TARGET,
            early_cow_capacity=8,
            cow_full_capacity_day=15,
            cow_branch_min_day=6,
            telemetry_filename=None,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(rows, seed_start, seeds, f"Animals V12 {args.stage}")
    result = summarize(float(TARGET), rows, elapsed)
    result.pop("time_exponent")
    result["max_cows"] = TARGET
    result["stage"] = args.stage
    result["passed"], result["criteria"] = passed(result)
    write_csv(output_dir / "summary.csv", [{k: v for k, v in result.items() if k != "criteria"}])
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
