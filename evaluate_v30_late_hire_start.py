"""Locked Workers V11 Validation/Holdout evaluator for start day 13."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V30_SHA256 = (
    "51F93870C5AFB149D6FB9B4BF89E4B590ACE39A18C4A5F2168ABB3E2B3936C24"
)
LOCKED_TRAIN_SHA256 = (
    "2E1C34437A2DECF56469DB3056966F03E23199F841463863E2C5C781FEA7E1C8"
)
TARGET = 13
STAGES = {
    "validation": (192000, 50, Path("benchmarks/workers_v11_validation")),
    "holdout": (193000, 100, Path("benchmarks/workers_v11_holdout")),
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
        "benchmarks/workers_v11_v30_late_hire_start_train25/"
        "start_day_13_train25.csv"
    )
    gate = Path(
        "benchmarks/workers_v11_v30_late_hire_start_train25/selection.json"
    )
    if sha256(train_csv) != LOCKED_TRAIN_SHA256:
        raise RuntimeError("Workers V11 locked TRAIN CSV hash mismatch")
    if not gate.is_file():
        raise RuntimeError("Workers V11 TRAIN25 selection is missing")
    selected = json.loads(gate.read_text(encoding="utf-8"))
    if not selected.get("passed") or selected.get("animal_phase_hire_min_day") != TARGET:
        raise RuntimeError("Workers V11 start day 13 is not locked")
    if sha256(Path("baselines/baseline_v30.py")) != BASELINE_V30_SHA256:
        raise RuntimeError("Frozen Baseline V30 hash mismatch")
    if stage == "holdout":
        validation = Path("benchmarks/workers_v11_validation/summary.json")
        if not validation.is_file() or not json.loads(
            validation.read_text(encoding="utf-8")
        ).get("passed"):
            raise RuntimeError("Workers V11 Validation has not passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    verify_locked_inputs(args.stage)
    seed_start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "start_day_13.csv"
    rows = load_rows(csv_path)
    if rows is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v30", num_seeds=seeds,
            csv_filename=csv_path, workers=args.workers, seed_start=seed_start,
            animal_phase_hire_floor=8, animal_phase_hire_min_day=TARGET,
            animal_phase_hire_max_day=27, telemetry_filename=None,
        )
        rows = load_rows(csv_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(rows, seed_start, seeds, f"Workers V11 {args.stage}")
    result = summarize(float(TARGET), rows, elapsed)
    result.pop("time_exponent")
    result["animal_phase_hire_min_day"] = TARGET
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
