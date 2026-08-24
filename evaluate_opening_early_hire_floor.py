"""Locked Opening V2 Validation/Holdout evaluator for early-hire floor 2."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V16_SHA256 = "9A8D247A9588940C2DC791B411DDD9FBCD6CBD3E580E5A88FD341223CFEAB6A2"
TARGET = 2
STAGES = {
    "validation": (96000, 50, Path("benchmarks/opening_v2_validation")),
    "holdout": (97000, 100, Path("benchmarks/opening_v2_holdout")),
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
    gate = Path("benchmarks/opening_v2_early_hire_floor_train25/selection.json")
    if not gate.is_file():
        raise RuntimeError("Opening V2 TRAIN25 selection is missing")
    selected = json.loads(gate.read_text(encoding="utf-8"))
    if not selected.get("passed") or selected.get("early_hire_floor") != TARGET:
        raise RuntimeError("Opening V2 floor 2 is not locked")
    if sha256(Path("baselines/baseline_v16.py")) != BASELINE_V16_SHA256:
        raise RuntimeError("Frozen Baseline V16 hash mismatch")
    if stage == "holdout":
        validation = Path("benchmarks/opening_v2_validation/summary.json")
        if not validation.is_file() or not json.loads(
            validation.read_text(encoding="utf-8")
        ).get("passed"):
            raise RuntimeError("Opening V2 Validation has not passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    verify_locked_inputs(args.stage)
    seed_start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "early_hire_floor_2.csv"
    rows = load_rows(path)
    if rows is None:
        started = time.perf_counter()
        rows = benchmark(
            agent_a=agent, agent_b="baseline_v16", num_seeds=seeds,
            csv_filename=path, workers=args.workers, seed_start=seed_start,
            early_hire_floor=TARGET,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(rows, seed_start, seeds, f"Opening V2 {args.stage}")
    result = summarize(float(TARGET), rows, elapsed)
    result.pop("time_exponent")
    result["early_hire_floor"] = TARGET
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
