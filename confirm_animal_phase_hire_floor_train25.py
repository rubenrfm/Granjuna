"""Workers V3: confirm late hire floors 5 and 6 on full TRAIN25."""

from __future__ import annotations

import argparse
import csv
import math
import statistics
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_late_cows import load_rows, paired_by_seed, write_csv
from grid_search_time_exponent import summarize


FLOORS = (5, 6)
TRAIN_START = 35000
LOCKED_SEEDS = 12
TOTAL_SEEDS = 25


def combine_rows(locked, additional):
    rows = [*locked, *additional]
    rows.sort(key=lambda row: (int(row["seed"]), int(row["seat_a"])))
    return rows


def direct_summary(rows_5, rows_6):
    paired_5 = paired_by_seed(rows_5)
    paired_6 = paired_by_seed(rows_6)
    differences = [paired_5[seed] - paired_6[seed] for seed in sorted(paired_5)]
    n = len(differences)
    direct_mean = statistics.fmean(differences)
    standard_error = (
        statistics.stdev(differences) / math.sqrt(n) if n > 1 else 0.0
    )
    half_width = 1.96 * standard_error
    return {
        "seeds": n,
        "direct_mean": direct_mean,
        "direct_median": statistics.median(differences),
        "ci95_low": direct_mean - half_width,
        "ci95_high": direct_mean + half_width,
        "floor_5_wins": sum(value > 0 for value in differences),
        "ties": sum(value == 0 for value in differences),
        "floor_6_wins": sum(value < 0 for value in differences),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=Path("benchmarks/workers_v3_animal_phase_hire_floor_train12"),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/workers_v3_animal_phase_hire_floor_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    all_rows = {}
    ranking = []
    for floor in FLOORS:
        locked = load_rows(
            args.source_dir / f"floor_{floor}.csv",
            TRAIN_START,
            LOCKED_SEEDS,
        )
        if locked is None:
            raise RuntimeError(f"Missing locked TRAIN12 results for floor {floor}")

        additional_path = args.output_dir / f"floor_{floor}_seeds_35012_35024.csv"
        additional = load_rows(
            additional_path,
            TRAIN_START + LOCKED_SEEDS,
            TOTAL_SEEDS - LOCKED_SEEDS,
        )
        if additional is None:
            additional = benchmark(
                agent_a=agent,
                agent_b="baseline_v8",
                num_seeds=TOTAL_SEEDS - LOCKED_SEEDS,
                csv_filename=additional_path,
                workers=args.workers,
                seed_start=TRAIN_START + LOCKED_SEEDS,
                animal_phase_hire_floor=floor,
            )

        combined = combine_rows(locked, additional)
        combined_path = args.output_dir / f"floor_{floor}.csv"
        write_csv(combined_path, combined)
        all_rows[floor] = combined

        result = summarize(float(floor), combined, 0, source="locked+executed")
        result.pop("time_exponent")
        result["animal_phase_hire_floor"] = floor
        ranking.append(result)

    ranking.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", ranking)
    direct = direct_summary(all_rows[5], all_rows[6])
    write_csv(args.output_dir / "direct_floor_5_minus_6.csv", [direct])

    for result in ranking:
        print(
            f"floor={result['animal_phase_hire_floor']}: "
            f"mean=${result['paired_margin_mean']:+,.2f}, "
            f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
            f"median=${result['paired_margin_median']:+,.2f}, "
            f"LCB95=${result['lcb95']:+,.2f}, "
            f"signs={result['positive_seeds']}/"
            f"{result['negative_seeds']}/{result['neutral_seeds']}"
        )
    print(
        f"D=PM(5)-PM(6): mean=${direct['direct_mean']:+,.2f}, "
        f"median=${direct['direct_median']:+,.2f}, "
        f"CI95=[${direct['ci95_low']:+,.2f}, ${direct['ci95_high']:+,.2f}], "
        f"5/tie/6={direct['floor_5_wins']}/{direct['ties']}/"
        f"{direct['floor_6_wins']}"
    )


if __name__ == "__main__":
    main()
