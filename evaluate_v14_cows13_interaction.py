"""Locked Animals V13 Validation/Holdout evaluator for V14 + 13 Cows."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_SHA = "713D41964CE8B718D90DEEBB06E227EE3F563A5DD0DD303BF38B0633C370F4A5"
STAGES = {
    "validation": (72000, 50, Path("benchmarks/animals_v13_validation")),
    "holdout": (73000, 100, Path("benchmarks/animals_v13_holdout")),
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


def verify(stage):
    gate = Path("benchmarks/animals_v13_v14_cows13_interaction_train25/selection.json")
    if not gate.is_file() or not json.loads(gate.read_text(encoding="utf-8")).get("passed"):
        raise RuntimeError("Animals V13 TRAIN25 has not passed")
    if sha256(Path("baselines/baseline_v14.py")) != BASELINE_SHA:
        raise RuntimeError("Frozen V14 hash mismatch")
    if stage == "holdout":
        path = Path("benchmarks/animals_v13_validation/summary.json")
        if not path.is_file() or not json.loads(path.read_text(encoding="utf-8")).get("passed"):
            raise RuntimeError("Animals V13 Validation has not passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    verify(args.stage)
    start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "max_cows_13.csv"
    rows = load_rows(csv_path)
    if rows is None:
        began = time.perf_counter()
        rows = benchmark(
            agent_a=agent, agent_b="baseline_v14", num_seeds=seeds,
            csv_filename=csv_path, workers=args.workers, seed_start=start,
            max_cows=13, telemetry_filename=None,
        )
        elapsed = time.perf_counter() - began
    else:
        elapsed = 0
    verify_slice(rows, start, seeds, f"Animals V13 {args.stage}")
    result = summarize(13.0, rows, elapsed)
    result.pop("time_exponent")
    result["max_cows"] = 13
    result["stage"] = args.stage
    result["passed"], result["criteria"] = passed(result)
    write_csv(output_dir / "summary.csv", [{k: v for k, v in result.items() if k != "criteria"}])
    (output_dir / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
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
