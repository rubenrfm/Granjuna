"""Locked Economy V5 Validation/Holdout evaluator versus frozen V19."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V19_SHA256 = (
    "E5E2DEC4EF1998EB4DA7DC6E81D62E7B4C10860644400865A1A810ED2A865FC5"
)
LOCKED_TRAIN_SHA256 = (
    "BA6AB424A6C3379BE994042197DC196B388327B6AF32172CEB8C01315B95A6FA"
)
STAGES = {
    "validation": (126000, 50, Path("benchmarks/economy_v5_validation")),
    "holdout": (127000, 100, Path("benchmarks/economy_v5_holdout")),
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
        "benchmarks/economy_v5_v19_no_fertilizer_train25/"
        "fertilizer_application_false.csv"
    )
    gate = Path(
        "benchmarks/economy_v5_v19_no_fertilizer_train25/selection.json"
    )
    if sha256(train_csv) != LOCKED_TRAIN_SHA256:
        raise RuntimeError("Economy V5 locked TRAIN CSV hash mismatch")
    if not gate.is_file() or not json.loads(
        gate.read_text(encoding="utf-8")
    ).get("passed"):
        raise RuntimeError("Economy V5 TRAIN25 has not passed")
    if sha256(Path("baselines/baseline_v19.py")) != BASELINE_V19_SHA256:
        raise RuntimeError("Frozen Baseline V19 hash mismatch")
    if stage == "holdout":
        validation = Path("benchmarks/economy_v5_validation/summary.json")
        if not validation.is_file() or not json.loads(
            validation.read_text(encoding="utf-8")
        ).get("passed"):
            raise RuntimeError("Economy V5 Validation has not passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    verify_locked_inputs(args.stage)
    seed_start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "fertilizer_application_false.csv"
    rows = load_rows(csv_path)
    if rows is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v19", num_seeds=seeds,
            csv_filename=csv_path, workers=args.workers, seed_start=seed_start,
            enable_fertilizer_application=False,
        )
        rows = load_rows(csv_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(rows, seed_start, seeds, f"Economy V5 {args.stage}")
    result = summarize(0.0, rows, elapsed)
    result.pop("time_exponent")
    result["enable_fertilizer_application"] = False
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
