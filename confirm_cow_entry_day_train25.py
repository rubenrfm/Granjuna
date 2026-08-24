"""Animals V3 TRAIN25 confirmation for Cow entry days 7 and 8 only."""

import argparse
import json
import math
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, strong, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import direct_comparison, summarize


DAYS = (7, 8)
HASHES = {
    7: "D2A518E3C7A49F2B095F7695F7F999449F0BF870951937A144A58B0428AA57C4",
    8: "478C5018B65AE4A0F4E9875536FFF98C350259B67E3DAC8312E8B03F34FF15F2",
}
EXPECTED = {
    7: (6427.416666666667, 6486.35, 6717.0, 5361.568088664476, 12, 0, 0),
    8: (5762.458333333333, 5989.5, 6052.25, 3951.3485738823674, 11, 1, 0),
}


def verify_reused(day, path, rows):
    if sha256(path) != HASHES[day]:
        raise ValueError(f"day={day}: TRAIN12 hash mismatch")
    verify_slice(rows, 17000, 12, f"day={day} TRAIN12")
    result = summarize(float(day), rows, 0.0)
    fields = (
        "paired_margin_mean", "paired_trimmed_mean", "paired_margin_median",
        "lcb95", "positive_seeds", "negative_seeds", "neutral_seeds",
    )
    for field, expected in zip(fields, EXPECTED[day]):
        actual = result[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"day={day}: {field} mismatch")
        elif actual != expected:
            raise ValueError(f"day={day}: {field} mismatch")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--reuse-dir", type=Path, default=Path("benchmarks/animals_v3_cow_entry_day_train12"))
    parser.add_argument("--output-dir", type=Path, default=Path("benchmarks/animals_v3_cow_entry_day_train25"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    full = {}
    elapsed = {}
    for day in DAYS:
        reused_path = args.reuse_dir / f"cow_day_{day}.csv"
        reused = load_rows(reused_path)
        if reused is None:
            raise ValueError(f"Missing day={day} TRAIN12")
        verify_reused(day, reused_path, reused)
        new_path = args.output_dir / f"cow_day_{day}_seeds_17012_17024.csv"
        new = load_rows(new_path)
        if new is None:
            started = time.perf_counter()
            new = benchmark(
                agent_a=agent, agent_b="baseline_v6", num_seeds=13,
                csv_filename=new_path, workers=args.workers, seed_start=17012,
                max_cows=5, cow_branch_min_day=day, telemetry_filename=None,
            )
            elapsed[day] = time.perf_counter() - started
        else:
            elapsed[day] = 0.0
        verify_slice(new, 17012, 13, f"day={day} extension")
        full[day] = sorted(reused + new, key=lambda row: (row["seed"], row["seat_a"]))
        verify_slice(full[day], 17000, 25, f"day={day} TRAIN25")
        write_csv(args.output_dir / f"cow_day_{day}_train25.csv", full[day])

    results = {}
    for day in DAYS:
        row = summarize(float(day), full[day], elapsed[day])
        row.pop("time_exponent")
        row["cow_branch_min_day"] = day
        results[day] = row
    direct_rows, direct = direct_comparison(7.0, full[7], 8.0, full[8])
    if strong(results[7]) and strong(results[8]) and direct["ci95_low"] > 0:
        selected, reason = 7, "direct_ci_favors_7"
    elif strong(results[7]) and strong(results[8]) and direct["ci95_high"] < 0:
        selected, reason = 8, "direct_ci_favors_8"
    elif strong(results[7]) and not strong(results[8]):
        selected, reason = 7, "only_7_strong"
    elif strong(results[8]) and not strong(results[7]):
        selected, reason = 8, "only_8_strong"
    elif strong(results[7]) and strong(results[8]):
        selected, reason = 8, "preregistered_later_entry_tiebreak"
    else:
        selected, reason = None, "no_strong_candidate"
    write_csv(args.output_dir / "ranking.csv", sorted(results.values(), key=lambda row: row["paired_margin_mean"], reverse=True))
    write_csv(args.output_dir / "direct_comparison_by_seed.csv", direct_rows)
    write_csv(args.output_dir / "direct_comparison_summary.csv", [direct])
    (args.output_dir / "selection.json").write_text(json.dumps({"selected_day": selected, "reason": reason, **direct}, indent=2) + "\n", encoding="utf-8")
    for day in DAYS:
        row = results[day]
        print(f"day={day}: mean=${row['paired_margin_mean']:+,.2f}, trimmed=${row['paired_trimmed_mean']:+,.2f}, median=${row['paired_margin_median']:+,.2f}, LCB95=${row['lcb95']:+,.2f}, signs={row['positive_seeds']}/{row['negative_seeds']}/{row['neutral_seeds']}")
    print(f"D=PM(7)-PM(8): mean=${direct['mean_difference']:+,.2f}, CI95=[${direct['ci95_low']:+,.2f}, ${direct['ci95_high']:+,.2f}], 7/ties/8={direct['left_wins']}/{direct['ties']}/{direct['right_wins']}")
    print(f"Selected day={selected} ({reason})")


if __name__ == "__main__":
    main()
