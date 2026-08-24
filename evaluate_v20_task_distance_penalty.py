"""Locked Scheduler V8 Validation/Holdout evaluator for penalty 50."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V20_SHA256 = (
    "71967F9AD71EE4ECF0A9EAFE8415430FFBD5B8EAF871110E42B937F69311BF31"
)
LOCKED_TRAIN_SHA256 = (
    "8DF744689F1DAB997AB4DB1827C683CC53803A4C6383EF82EE28FA59CDAADE0D"
)
TARGET = 50
STAGES = {
    "validation": (129000, 50, Path("benchmarks/scheduler_v8_validation")),
    "holdout": (130000, 100, Path("benchmarks/scheduler_v8_holdout")),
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
    train_csv = Path(
        "benchmarks/scheduler_v8_v20_distance_train25/penalty_50_train25.csv"
    )
    gate = Path(
        "benchmarks/scheduler_v8_v20_distance_train25/selection.json"
    )
    if sha256(train_csv) != LOCKED_TRAIN_SHA256:
        raise RuntimeError("Scheduler V8 locked TRAIN CSV hash mismatch")
    if not gate.is_file() or not json.loads(
        gate.read_text(encoding="utf-8")
    ).get("passed"):
        raise RuntimeError("Scheduler V8 TRAIN25 has not passed")
    if sha256(Path("baselines/baseline_v20.py")) != BASELINE_V20_SHA256:
        raise RuntimeError("Frozen Baseline V20 hash mismatch")
    if stage == "holdout":
        validation = Path("benchmarks/scheduler_v8_validation/summary.json")
        if not validation.is_file() or not json.loads(
            validation.read_text(encoding="utf-8")
        ).get("passed"):
            raise RuntimeError("Scheduler V8 Validation has not passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    verify_locked_inputs(args.stage)
    seed_start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "task_distance_penalty_50.csv"
    rows = load_rows(csv_path)
    if rows is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v20", num_seeds=seeds,
            csv_filename=csv_path, workers=args.workers, seed_start=seed_start,
            task_distance_penalty=TARGET,
            enable_fertilizer_application=False,
        )
        rows = load_rows(csv_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(rows, seed_start, seeds, f"Scheduler V8 {args.stage}")
    result = summarize(float(TARGET), rows, elapsed)
    result.pop("time_exponent")
    result["task_distance_penalty"] = TARGET
    result["stage"] = args.stage
    result["passed"], result["criteria"] = passed(result)
    write_csv(output_dir / "summary.csv", [
        {key: value for key, value in result.items() if key != "criteria"}
    ])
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
