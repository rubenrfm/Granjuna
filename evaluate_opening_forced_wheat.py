"""Locked Opening V1 Validation/Holdout evaluator for no forced Wheat."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V15_SHA256 = "2B7D674C676F23403D14F0F559549F03F49821A1A0B7180741AB2B106C97ABB5"
TARGET = -1
STAGES = {
    "validation": (93000, 50, Path("benchmarks/opening_v1_validation")),
    "holdout": (94000, 100, Path("benchmarks/opening_v1_holdout")),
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
    gate = Path("benchmarks/opening_v1_forced_wheat_train25/selection.json")
    if not gate.is_file():
        raise RuntimeError("Opening V1 TRAIN25 selection is missing")
    selected = json.loads(gate.read_text(encoding="utf-8"))
    ranking = selected.get("ranking", [])
    direct = selected.get("direct_comparison", {})
    if (
        not ranking
        or ranking[0].get("forced_wheat_purchase_last_day") != TARGET
        or not ranking[0].get("passed")
        or direct.get("ci95_low", 0) <= 0
    ):
        raise RuntimeError("Opening V1 no-Wheat candidate is not locked")
    if sha256(Path("baselines/baseline_v15.py")) != BASELINE_V15_SHA256:
        raise RuntimeError("Frozen Baseline V15 hash mismatch")
    if stage == "holdout":
        validation = Path("benchmarks/opening_v1_validation/summary.json")
        if not validation.is_file() or not json.loads(
            validation.read_text(encoding="utf-8")
        ).get("passed"):
            raise RuntimeError("Opening V1 Validation has not passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    verify_locked_inputs(args.stage)
    seed_start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "forced_wheat_last_day_none.csv"
    rows = load_rows(csv_path)
    if rows is None:
        started = time.perf_counter()
        rows = benchmark(
            agent_a=agent, agent_b="baseline_v15", num_seeds=seeds,
            csv_filename=csv_path, workers=args.workers, seed_start=seed_start,
            forced_wheat_purchase_last_day=TARGET,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(rows, seed_start, seeds, f"Opening V1 {args.stage}")
    result = summarize(float(TARGET), rows, elapsed)
    result.pop("time_exponent")
    result["forced_wheat_purchase_last_day"] = TARGET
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
