"""Animals V20: confirm mature Cow capacities 16 and 17 on TRAIN25."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import direct_comparison, summarize


BASELINE_V27_SHA256 = (
    "C67A179869E2A54436F4843847C28ABCE09368AE2CBB0491F4C65A985C2268A5"
)
CAPACITIES = (16, 17)
HASHES = {
    16: "AEE23C0A7D2563091FC18FA58868142112B90137C3D38AFF38B8D02CDBC567F3",
    17: "B22BF0ABD756DA1A9C2677951BCDDE84367D0E6F04F0350E34E2E3AA9C0176DD",
}


def eligible(row):
    return (
        row["paired_margin_mean"] > 0
        and row["paired_trimmed_mean"] > 0
        and row["paired_margin_median"] > 0
        and row["positive_seeds"] > row["negative_seeds"]
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/animals_v20_v27_cow_capacity_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v20_v27_cow_capacity_train25"),
    )
    args = parser.parse_args()
    if sha256(Path("baselines/baseline_v27.py")) != BASELINE_V27_SHA256:
        raise RuntimeError("Frozen Baseline V27 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    full = {}
    elapsed = {}
    for capacity in CAPACITIES:
        old_path = args.reuse_dir / f"max_cows_{capacity}.csv"
        old = load_rows(old_path)
        if old is None or sha256(old_path) != HASHES[capacity]:
            raise ValueError(f"Invalid locked capacity={capacity} TRAIN12")
        verify_slice(old, 173000, 12, f"capacity={capacity} TRAIN12")

        new_path = args.output_dir / f"max_cows_{capacity}_seeds_173012_173024.csv"
        new = load_rows(new_path)
        if new is None:
            started = time.perf_counter()
            benchmark(
                agent_a=agent, agent_b="baseline_v27", num_seeds=13,
                csv_filename=new_path, workers=args.workers, seed_start=173012,
                max_cows=capacity, early_cow_capacity=8,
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
            new = load_rows(new_path)
            elapsed[capacity] = time.perf_counter() - started
        else:
            elapsed[capacity] = 0.0
        verify_slice(new, 173012, 13, f"capacity={capacity} TRAIN extension")
        full[capacity] = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
        verify_slice(full[capacity], 173000, 25, f"capacity={capacity} TRAIN25")
        write_csv(
            args.output_dir / f"max_cows_{capacity}_train25.csv",
            full[capacity],
        )

    results = {}
    for capacity in CAPACITIES:
        row = summarize(float(capacity), full[capacity], elapsed[capacity])
        row.pop("time_exponent")
        row["max_cows"] = capacity
        row["eligible"] = eligible(row)
        results[capacity] = row
    detail, direct = direct_comparison(16.0, full[16], 17.0, full[17])

    if eligible(results[16]) and eligible(results[17]) and direct["ci95_low"] > 0:
        selected, reason = 16, "direct_ci_favors_16"
    elif eligible(results[16]) and eligible(results[17]) and direct["ci95_high"] < 0:
        selected, reason = 17, "direct_ci_favors_17"
    elif eligible(results[16]) and not eligible(results[17]):
        selected, reason = 16, "only_16_eligible"
    elif eligible(results[17]) and not eligible(results[16]):
        selected, reason = 17, "only_17_eligible"
    elif eligible(results[16]) and eligible(results[17]):
        selected, reason = 16, "preregistered_lower_capacity_tiebreak"
    else:
        selected, reason = None, "no_eligible_candidate"

    ranking = sorted(results.values(), key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", ranking)
    write_csv(args.output_dir / "direct_comparison_by_seed.csv", detail)
    write_csv(args.output_dir / "direct_comparison_summary.csv", [direct])
    combined_hashes = {
        str(capacity): sha256(
            args.output_dir / f"max_cows_{capacity}_train25.csv"
        ) for capacity in CAPACITIES
    }
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "selected_capacity": selected,
            "reason": reason,
            "rule": (
                "Direct CI decides if conclusive; only eligible candidate wins; "
                "otherwise capacity 16 is the preregistered lower-intervention tiebreak."
            ),
            "ranking": ranking,
            "direct": direct,
            "combined_csv_sha256": combined_hashes,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for capacity in CAPACITIES:
        row = results[capacity]
        print(
            f"cows={capacity}: mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, eligible={row['eligible']}"
        )
    print(
        f"D=PM(16)-PM(17): mean=${direct['mean_difference']:+,.2f}, "
        f"median=${direct['median_difference']:+,.2f}, "
        f"CI95=[${direct['ci95_low']:+,.2f},${direct['ci95_high']:+,.2f}], "
        f"16/ties/17={direct['left_wins']}/{direct['ties']}/{direct['right_wins']}"
    )
    print(f"Selected capacity={selected} ({reason})")
    print(f"Combined hashes: {combined_hashes}")


if __name__ == "__main__":
    main()
