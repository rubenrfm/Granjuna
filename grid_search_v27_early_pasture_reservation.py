"""Animals V19: reserve opening crop slots for day-6 Cow pastures."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import sha256
from grid_search_first_expansion_productive import write_csv
from grid_search_late_cows import paired_by_seed
from grid_search_time_exponent import load_reusable_rows, summarize


BASELINE_V27_SHA256 = (
    "C67A179869E2A54436F4843847C28ABCE09368AE2CBB0491F4C65A985C2268A5"
)
RESERVED_TILES = (0, 1, 2, 3, 4, 6, 8)
CONTROL = 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=170000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--reserved-tiles", type=int, nargs="+", default=RESERVED_TILES)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v19_v27_early_pasture_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.reserved_tiles or any(
        value < 0 or value > 8 for value in args.reserved_tiles
    ):
        raise ValueError("Grid must contain V27 control 0 and stay within 0..8")
    if sha256(Path("baselines/baseline_v27.py")) != BASELINE_V27_SHA256:
        raise RuntimeError("Frozen Baseline V27 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for reserved in args.reserved_tiles:
        path = args.output_dir / f"reserved_{reserved}.csv"
        rows = (
            load_reusable_rows(path, args.seed_start, args.seeds)
            if path.is_file() else None
        )
        if rows is None:
            started = time.perf_counter()
            benchmark(
                agent_a=agent, agent_b="baseline_v27", num_seeds=args.seeds,
                csv_filename=path, workers=args.workers,
                seed_start=args.seed_start,
                animal_feed_wheat_score_weight=1.60,
                animal_feed_wheat_buffer=2,
                animal_feed_purchase_interval_hours=6,
                animal_feed_purchase_hour_offset=0,
                animal_feed_purchase_min_days_left=7,
                animal_wheat_sell_reserve_per_animal=2,
                prefer_near_shed_pastures=False,
                early_pasture_reserved_tiles=reserved,
                sell_interval_hours=1, sell_min_shed_total=10,
                sell_max_units_per_item=50, task_distance_penalty=50,
                enable_fertilizer_application=False,
            )
            rows = load_reusable_rows(path, args.seed_start, args.seeds)
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"
        result = summarize(float(reserved), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["early_pasture_reserved_tiles"] = reserved
        result["passed_train_filter"] = (
            reserved != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if reserved == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Reserved-tiles control 0 failed exact V27 control")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Animals V19 V27 early Cow pasture reservation",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "natural_upper_boundary": 8,
            "rule": (
                "Changed reservation needs positive paired mean, trimmed mean "
                "and median, with positive signs exceeding negative. LCB95>0 "
                "is strong. Eight is final because early Cow capacity is eight."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for row in results:
        print(
            f"reserved={row['early_pasture_reserved_tiles']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, WR={row['win_rate']:.2%}, "
            f"passed={row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
