"""Market V11: confirm Wheat sale reserve 3 on full TRAIN25."""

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
RESERVE = 3
TRAIN12_SHA256 = (
    "123CA86107929365B9DB5955230C2906EC390599BDA61EFF6B57A830536A99F6"
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/market_v11_v27_wheat_sell_reserve_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v11_v27_wheat_sell_reserve_train25"),
    )
    args = parser.parse_args()
    if sha256(Path("baselines/baseline_v27.py")) != BASELINE_V27_SHA256:
        raise RuntimeError("Frozen Baseline V27 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    old_path = args.reuse_dir / f"reserve_{RESERVE}.csv"
    old = load_rows(old_path)
    if old is None or sha256(old_path) != TRAIN12_SHA256:
        raise ValueError("Invalid locked reserve=3 TRAIN12")
    verify_slice(old, 167000, 12, "reserve=3 TRAIN12")

    new_path = args.output_dir / "reserve_3_seeds_167012_167024.csv"
    new = load_rows(new_path)
    if new is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v27", num_seeds=13,
            csv_filename=new_path, workers=args.workers, seed_start=167012,
            animal_feed_wheat_score_weight=1.60,
            animal_feed_wheat_buffer=2,
            animal_feed_purchase_interval_hours=6,
            animal_feed_purchase_hour_offset=0,
            animal_feed_purchase_min_days_left=7,
            animal_wheat_sell_reserve_per_animal=RESERVE,
            prefer_near_shed_pastures=False,
            sell_interval_hours=1, sell_min_shed_total=10,
            sell_max_units_per_item=50, task_distance_penalty=50,
            enable_fertilizer_application=False,
        )
        new = load_rows(new_path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(new, 167012, 13, "reserve=3 TRAIN extension")

    full = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
    verify_slice(full, 167000, 25, "reserve=3 TRAIN25")
    combined_path = args.output_dir / "reserve_3_train25.csv"
    write_csv(combined_path, full)
    result = summarize(float(RESERVE), full, elapsed)
    result.pop("time_exponent")
    result["animal_wheat_sell_reserve_per_animal"] = RESERVE
    passed = (
        result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
    )
    result["passed_train25"] = passed
    result["strong_lcb95"] = result["lcb95"] > 0
    result["combined_csv_sha256"] = sha256(combined_path)
    write_csv(args.output_dir / "ranking.csv", [result])
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "selected_reserve": RESERVE if passed else None,
            "reason": "minimum_exact_plateau_candidate_passed" if passed else "failed_train25",
            "rule": (
                "Advance iff paired mean, trimmed mean and median are positive "
                "and positive seeds exceed negative; LCB95>0 is strong."
            ),
            "result": result,
        }, indent=2) + "\n", encoding="utf-8",
    )
    print(
        f"reserve={RESERVE}: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, WR={result['win_rate']:.2%}, "
        f"passed={passed}"
    )
    print(f"Combined CSV SHA-256: {result['combined_csv_sha256']}")


if __name__ == "__main__":
    main()
