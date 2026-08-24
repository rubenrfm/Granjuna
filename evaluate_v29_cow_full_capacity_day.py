"""Locked Animals V23 Validation/Holdout evaluator for full-capacity day 12."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V29_SHA256 = (
    "D6BFD907FE68DC5E12567D3422C38D954EC3CAD8F7D1A403C756CD8965560F43"
)
LOCKED_TRAIN_SHA256 = (
    "C0082ADE61BCD840A9C5099D2EF3F3D9EFA8500BB62D398D9F9001DEA4F95475"
)
TARGET = 12
STAGES = {
    "validation": (189000, 50, Path("benchmarks/animals_v23_validation")),
    "holdout": (190000, 100, Path("benchmarks/animals_v23_holdout")),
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
    train_csv = Path(
        "benchmarks/animals_v23_v29_cow_full_day_train25/"
        "full_capacity_day_12_train25.csv"
    )
    gate = Path(
        "benchmarks/animals_v23_v29_cow_full_day_train25/selection.json"
    )
    if sha256(train_csv) != LOCKED_TRAIN_SHA256:
        raise RuntimeError("Animals V23 locked TRAIN CSV hash mismatch")
    if not gate.is_file():
        raise RuntimeError("Animals V23 TRAIN25 selection is missing")
    selected = json.loads(gate.read_text(encoding="utf-8"))
    if not selected.get("passed") or selected.get("cow_full_capacity_day") != TARGET:
        raise RuntimeError("Animals V23 day 12 is not locked")
    if sha256(Path("baselines/baseline_v29.py")) != BASELINE_V29_SHA256:
        raise RuntimeError("Frozen Baseline V29 hash mismatch")
    if stage == "holdout":
        validation = Path("benchmarks/animals_v23_validation/summary.json")
        if not validation.is_file() or not json.loads(
            validation.read_text(encoding="utf-8")
        ).get("passed"):
            raise RuntimeError("Animals V23 Validation has not passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    verify_locked_inputs(args.stage)
    seed_start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "full_capacity_day_12.csv"
    rows = load_rows(csv_path)
    if rows is None:
        started = time.perf_counter()
        rows = benchmark(
            agent_a=agent, agent_b="baseline_v29", num_seeds=seeds,
            csv_filename=csv_path, workers=args.workers, seed_start=seed_start,
            cow_full_capacity_day=TARGET, telemetry_filename=None,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(rows, seed_start, seeds, f"Animals V23 {args.stage}")
    result = summarize(float(TARGET), rows, elapsed)
    result.pop("time_exponent")
    result["cow_full_capacity_day"] = TARGET
    result["stage"] = args.stage
    result["passed"], result["criteria"] = passed(result)
    write_csv(
        output_dir / "summary.csv",
        [{key: value for key, value in result.items() if key != "criteria"}],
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
