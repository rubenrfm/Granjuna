"""Locked Market V10 Validation/Holdout evaluator for horizon 7."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V26_SHA256 = (
    "1B023BC4B2480FA1F85A3E43563A2FA16695D5BD9F869FF325969114244C0C9E"
)
LOCKED_TRAIN_SHA256 = (
    "2507676678C222DB6D7059B510A9B1E6E823BA905FC3835EAB591ABA52B2CF36"
)
TARGET = 7
STAGES = {
    "validation": (165000, 50, Path("benchmarks/market_v10_validation")),
    "holdout": (166000, 100, Path("benchmarks/market_v10_holdout")),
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
        "benchmarks/market_v10_v26_feed_purchase_horizon_train25/"
        "horizon_7_train25.csv"
    )
    gate = Path(
        "benchmarks/market_v10_v26_feed_purchase_horizon_train25/selection.json"
    )
    if sha256(train_csv) != LOCKED_TRAIN_SHA256:
        raise RuntimeError("Market V10 locked TRAIN CSV hash mismatch")
    if not gate.is_file() or json.loads(gate.read_text(encoding="utf-8")).get(
        "selected_horizon"
    ) != TARGET:
        raise RuntimeError("Market V10 TRAIN25 did not select horizon 7")
    if sha256(Path("baselines/baseline_v26.py")) != BASELINE_V26_SHA256:
        raise RuntimeError("Frozen Baseline V26 hash mismatch")
    if stage == "holdout":
        validation = Path("benchmarks/market_v10_validation/summary.json")
        if not validation.is_file() or not json.loads(
            validation.read_text(encoding="utf-8")
        ).get("passed"):
            raise RuntimeError("Market V10 Validation has not passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    verify_locked_inputs(args.stage)
    seed_start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "feed_purchase_horizon_7.csv"
    rows = load_rows(csv_path)
    if rows is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v26", num_seeds=seeds,
            csv_filename=csv_path, workers=args.workers, seed_start=seed_start,
            animal_feed_wheat_score_weight=1.60,
            animal_feed_wheat_buffer=2,
            animal_feed_purchase_interval_hours=6,
            animal_feed_purchase_hour_offset=0,
            animal_feed_purchase_min_days_left=TARGET,
            sell_interval_hours=1, sell_min_shed_total=10,
            sell_max_units_per_item=50, task_distance_penalty=50,
            enable_fertilizer_application=False,
        )
        rows = load_rows(csv_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(rows, seed_start, seeds, f"Market V10 {args.stage}")
    result = summarize(float(TARGET), rows, elapsed)
    result.pop("time_exponent")
    result["animal_feed_purchase_min_days_left"] = TARGET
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
