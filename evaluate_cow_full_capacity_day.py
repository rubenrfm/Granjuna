"""Locked Animals V11 Validation/Holdout evaluator for full Cow day 15."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V12_SHA256 = (
    "D01A2D2F50B4B8E328C6102BE9E8ABDCB5DC665CC1C92CE175D392A3451AE37D"
)
TARGET_DAY = 15
STAGES = {
    "validation": (63000, 50, Path("benchmarks/animals_v11_validation")),
    "holdout": (64000, 100, Path("benchmarks/animals_v11_holdout")),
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
    gate = Path("benchmarks/animals_v11_cow_full_capacity_day_train25/selection.json")
    if not gate.is_file():
        raise RuntimeError("Animals V11 TRAIN25 selection is missing")
    selected = json.loads(gate.read_text(encoding="utf-8"))
    if not selected.get("passed") or selected.get("cow_full_capacity_day") != TARGET_DAY:
        raise RuntimeError("Animals V11 day 15 is not locked")
    if sha256(Path("baselines/baseline_v12.py")) != BASELINE_V12_SHA256:
        raise RuntimeError("Frozen Baseline V12 hash mismatch")
    if stage == "holdout":
        validation = Path("benchmarks/animals_v11_validation/summary.json")
        if not validation.is_file() or not json.loads(
            validation.read_text(encoding="utf-8")
        ).get("passed"):
            raise RuntimeError("Animals V11 Validation has not passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    verify_locked_inputs(args.stage)

    seed_start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "cow_full_capacity_day_15.csv"
    rows = load_rows(csv_path)
    if rows is None:
        started = time.perf_counter()
        rows = benchmark(
            agent_a=agent,
            agent_b="baseline_v12",
            num_seeds=seeds,
            csv_filename=csv_path,
            workers=args.workers,
            seed_start=seed_start,
            early_cow_capacity=8,
            cow_full_capacity_day=TARGET_DAY,
            cow_branch_min_day=6,
            telemetry_filename=None,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(rows, seed_start, seeds, f"Animals V11 {args.stage}")
    result = summarize(float(TARGET_DAY), rows, elapsed)
    result.pop("time_exponent")
    result["cow_full_capacity_day"] = TARGET_DAY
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
