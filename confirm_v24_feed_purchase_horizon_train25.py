"""Market V9: confirm terminal feed-purchase horizons 5 and 6 on TRAIN25."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, strong, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import direct_comparison, summarize


BASELINE_V24_SHA256 = (
    "B9CCB7CA3617FB5F7925E00C28F904FA39EB018CD13482F5B9C0D0982C0DCEDD"
)
HORIZONS = (5, 6)
HASHES = {
    5: "A2D432E98BB9D0DD3A2A294DC8E40C1B5AAACB3307764AC4BFA018585AAD899E",
    6: "95D2852D7B7D2A7B971BC029C56190C738D2EABA5B378279B96612CC3CB3C3A0",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/market_v9_v24_feed_purchase_horizon_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v9_v24_feed_purchase_horizon_train25"),
    )
    args = parser.parse_args()
    if sha256(Path("baselines/baseline_v24.py")) != BASELINE_V24_SHA256:
        raise RuntimeError("Frozen Baseline V24 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    full = {}
    elapsed = {}
    for horizon in HORIZONS:
        old_path = args.reuse_dir / f"horizon_{horizon}.csv"
        old = load_rows(old_path)
        if old is None or sha256(old_path) != HASHES[horizon]:
            raise ValueError(f"Invalid locked horizon={horizon} TRAIN12")
        verify_slice(old, 158000, 12, f"horizon={horizon} TRAIN12")

        new_path = args.output_dir / f"horizon_{horizon}_seeds_158012_158024.csv"
        new = load_rows(new_path)
        if new is None:
            started = time.perf_counter()
            benchmark(
                agent_a=agent, agent_b="baseline_v24", num_seeds=13,
                csv_filename=new_path, workers=args.workers, seed_start=158012,
                animal_feed_wheat_buffer=2,
                animal_feed_purchase_interval_hours=6,
                animal_feed_purchase_hour_offset=0,
                animal_feed_purchase_min_days_left=horizon,
                sell_interval_hours=1, sell_min_shed_total=10,
                sell_max_units_per_item=50, task_distance_penalty=50,
                enable_fertilizer_application=False,
            )
            new = load_rows(new_path)
            elapsed[horizon] = time.perf_counter() - started
        else:
            elapsed[horizon] = 0.0
        verify_slice(new, 158012, 13, f"horizon={horizon} TRAIN extension")
        full[horizon] = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
        verify_slice(full[horizon], 158000, 25, f"horizon={horizon} TRAIN25")
        write_csv(args.output_dir / f"horizon_{horizon}_train25.csv", full[horizon])

    results = {}
    for horizon in HORIZONS:
        row = summarize(float(horizon), full[horizon], elapsed[horizon])
        row.pop("time_exponent")
        row["animal_feed_purchase_min_days_left"] = horizon
        results[horizon] = row
    detail, direct = direct_comparison(5.0, full[5], 6.0, full[6])
    if strong(results[5]) and strong(results[6]) and direct["ci95_low"] > 0:
        selected, reason = 5, "direct_ci_favors_5"
    elif strong(results[5]) and strong(results[6]) and direct["ci95_high"] < 0:
        selected, reason = 6, "direct_ci_favors_6"
    elif strong(results[5]) and not strong(results[6]):
        selected, reason = 5, "only_5_strong"
    elif strong(results[6]) and not strong(results[5]):
        selected, reason = 6, "only_6_strong"
    elif strong(results[5]) and strong(results[6]):
        selected, reason = 5, "preregistered_less_aggressive_tiebreak"
    else:
        selected, reason = None, "no_strong_candidate"

    ranking = sorted(results.values(), key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", ranking)
    write_csv(args.output_dir / "direct_comparison_by_seed.csv", detail)
    write_csv(args.output_dir / "direct_comparison_summary.csv", [direct])
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "selected_horizon": selected, "reason": reason,
            "ranking": ranking, "direct": direct,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for horizon in HORIZONS:
        row = results[horizon]
        print(
            f"horizon={horizon}: mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/{row['neutral_seeds']}"
        )
    print(
        f"D=PM(5)-PM(6): mean=${direct['mean_difference']:+,.2f}, "
        f"median=${direct['median_difference']:+,.2f}, "
        f"CI95=[${direct['ci95_low']:+,.2f},${direct['ci95_high']:+,.2f}], "
        f"5/ties/6={direct['left_wins']}/{direct['ties']}/{direct['right_wins']}"
    )
    print(f"Selected horizon={selected} ({reason})")


if __name__ == "__main__":
    main()
