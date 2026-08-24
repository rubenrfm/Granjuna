"""Locked Animals V20 Validation/Holdout evaluator for MAX_COWS=16."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V27_SHA256 = (
    "C67A179869E2A54436F4843847C28ABCE09368AE2CBB0491F4C65A985C2268A5"
)
LOCKED_TRAIN_SHA256 = (
    "A660310A9A2BC994152C66AA7C8F3022DD884DE39C52D287EA1AB3E9E95FAFCF"
)
TARGET = 16
STAGES = {
    "validation": (174000, 50, Path("benchmarks/animals_v20_validation")),
    "holdout": (175000, 100, Path("benchmarks/animals_v20_holdout")),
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
        "benchmarks/animals_v20_v27_cow_capacity_train25/"
        "max_cows_16_train25.csv"
    )
    gate = Path(
        "benchmarks/animals_v20_v27_cow_capacity_train25/selection.json"
    )
    if sha256(train_csv) != LOCKED_TRAIN_SHA256:
        raise RuntimeError("Animals V20 locked TRAIN CSV hash mismatch")
    if not gate.is_file() or json.loads(gate.read_text(encoding="utf-8")).get(
        "selected_capacity"
    ) != TARGET:
        raise RuntimeError("Animals V20 TRAIN25 did not select capacity 16")
    if sha256(Path("baselines/baseline_v27.py")) != BASELINE_V27_SHA256:
        raise RuntimeError("Frozen Baseline V27 hash mismatch")
    if stage == "holdout":
        validation = Path("benchmarks/animals_v20_validation/summary.json")
        if not validation.is_file() or not json.loads(
            validation.read_text(encoding="utf-8")
        ).get("passed"):
            raise RuntimeError("Animals V20 Validation has not passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    verify_locked_inputs(args.stage)
    seed_start, seeds, output_dir = STAGES[args.stage]
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "max_cows_16.csv"
    rows = load_rows(csv_path)
    if rows is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v27", num_seeds=seeds,
            csv_filename=csv_path, workers=args.workers, seed_start=seed_start,
            max_cows=TARGET, early_cow_capacity=8,
            cow_full_capacity_day=15, cow_branch_min_day=6,
            animal_feed_wheat_score_weight=1.60,
            animal_feed_wheat_buffer=2,
            animal_feed_purchase_interval_hours=6,
            animal_feed_purchase_hour_offset=0,
            animal_feed_purchase_min_days_left=7,
            animal_wheat_sell_reserve_per_animal=2,
            prefer_near_shed_pastures=False,
            early_pasture_reserved_tiles=0,
            sell_interval_hours=1, sell_min_shed_total=10,
            sell_max_units_per_item=50, task_distance_penalty=50,
            enable_fertilizer_application=False,
        )
        rows = load_rows(csv_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(rows, seed_start, seeds, f"Animals V20 {args.stage}")
    result = summarize(float(TARGET), rows, elapsed)
    result.pop("time_exponent")
    result["max_cows"] = TARGET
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
