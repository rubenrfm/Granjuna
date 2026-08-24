"""Crops V1: extend locked V25 feed-Wheat weight 1.60 to TRAIN25."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V25_SHA256 = (
    "38EC8A69D004940ABB1F9EB698199E6B42B5F0AB5CC9C0655E61A2996A6F452F"
)
LOCKED_HASH = "FC8D63DD5AC2FCB26A751815DF322564B2DBD175933FD3A779A7824368DD9106"
TARGET = 1.60


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/crops_v1_v25_animal_feed_wheat_score_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/crops_v1_v25_animal_feed_wheat_score_train25"),
    )
    args = parser.parse_args()
    if sha256(Path("baselines/baseline_v25.py")) != BASELINE_V25_SHA256:
        raise RuntimeError("Frozen Baseline V25 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    old_path = args.reuse_dir / "weight_1p60.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != LOCKED_HASH:
        raise ValueError("Invalid locked Crops V1 TRAIN12")
    verify_slice(old, 161000, 12, "Crops V1 TRAIN12")

    new_path = args.output_dir / "weight_1p60_seeds_161012_161024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v25", num_seeds=13,
            csv_filename=new_path, workers=args.workers, seed_start=161012,
            animal_feed_wheat_score_weight=TARGET,
            animal_feed_wheat_buffer=2,
            animal_feed_purchase_interval_hours=6,
            animal_feed_purchase_hour_offset=0,
            animal_feed_purchase_min_days_left=5,
            sell_interval_hours=1, sell_min_shed_total=10,
            sell_max_units_per_item=50, task_distance_penalty=50,
            enable_fertilizer_application=False,
        )
        new = load_rows(new_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(new, 161012, 13, "Crops V1 TRAIN extension")
    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 161000, 25, "Crops V1 TRAIN25")
    write_csv(args.output_dir / "weight_1p60_train25.csv", full)
    result = summarize(TARGET, full, elapsed)
    result.pop("time_exponent")
    result["animal_feed_wheat_score_weight"] = TARGET
    result["passed"] = (
        result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
    )
    write_csv(args.output_dir / "summary.csv", [result])
    (args.output_dir / "selection.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"weight=1.60: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, WR={result['win_rate']:.2%}, "
        f"passed={result['passed']}"
    )


if __name__ == "__main__":
    main()
