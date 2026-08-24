"""Opening V1: extend locked last-day -1 and 0 candidates to TRAIN25."""

import argparse
import csv
import hashlib
import json
import math
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


CANDIDATES = (-1, 0)
LOCKED_HASHES = {
    -1: "FE00B2E5D981E888566870BC19B4561A3BEBAD56CCD1234E23B0119BF365B39B",
    0: "365B1AAE7147C19320929AAAE5D756DD9E41B731838AD9BE18F597C812AD2916",
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def paired(rows):
    by_seed = {}
    for row in rows:
        by_seed.setdefault(int(row["seed"]), []).append(float(row["margin"]))
    return {seed: statistics.mean(values) for seed, values in sorted(by_seed.items())}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--reuse-dir", type=Path,
                        default=Path("benchmarks/opening_v1_forced_wheat_train12"))
    parser.add_argument("--output-dir", type=Path,
                        default=Path("benchmarks/opening_v1_forced_wheat_train25"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    full_by_candidate = {}
    ranking = []
    for candidate in CANDIDATES:
        label = "none" if candidate == -1 else str(candidate)
        old_path = args.reuse_dir / f"forced_wheat_last_day_{label}.csv"
        old = load_rows(old_path)
        if old is None or sha256(old_path) != LOCKED_HASHES[candidate]:
            raise ValueError(f"Invalid locked TRAIN12 for last day {candidate}")
        verify_slice(old, 92000, 12, f"last day {candidate} TRAIN12")

        new_path = args.output_dir / f"last_day_{label}_seeds_92012_92024.csv"
        new = load_rows(new_path)
        if new is None:
            started = time.perf_counter()
            new = benchmark(
                agent_a=agent, agent_b="baseline_v15", num_seeds=13,
                csv_filename=new_path, workers=args.workers, seed_start=92012,
                forced_wheat_purchase_last_day=candidate,
            )
            elapsed = time.perf_counter() - started
        else:
            elapsed = 0.0
        verify_slice(new, 92012, 13, f"last day {candidate} TRAIN extension")
        full = sorted(old + new,
                      key=lambda row: (int(row["seed"]), int(row["seat_a"])))
        verify_slice(full, 92000, 25, f"last day {candidate} TRAIN25")
        write_csv(args.output_dir / f"last_day_{label}_train25.csv", full)
        full_by_candidate[candidate] = full

        result = summarize(float(candidate), full, elapsed)
        result.pop("time_exponent")
        result["forced_wheat_purchase_last_day"] = candidate
        result["passed"] = (
            result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        ranking.append(result)

    left = paired(full_by_candidate[-1])
    right = paired(full_by_candidate[0])
    differences = [left[seed] - right[seed] for seed in left]
    mean = statistics.mean(differences)
    sd = statistics.stdev(differences)
    moe = 1.96 * sd / math.sqrt(len(differences))
    direct = {
        "definition": "PM(-1)-PM(0)", "mean": mean,
        "median": statistics.median(differences),
        "ci95_low": mean - moe, "ci95_high": mean + moe,
        "minus_one_wins": sum(value > 0 for value in differences),
        "ties": sum(value == 0 for value in differences),
        "zero_wins": sum(value < 0 for value in differences),
    }
    direct_rows = [
        {"seed": seed, "pm_minus_one": left[seed], "pm_zero": right[seed],
         "difference": left[seed] - right[seed]}
        for seed in left
    ]
    with (args.output_dir / "direct_comparison_by_seed.csv").open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=list(direct_rows[0]))
        writer.writeheader()
        writer.writerows(direct_rows)

    ranking.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", ranking)
    selection = {
        "ranking": ranking, "direct_comparison": direct,
        "decision_rule": (
            "If both remain robust and direct CI95 excludes zero, select the "
            "favored candidate. If direct comparison is inconclusive, select "
            "-1 only when mean, trimmed mean, median and LCB95 are all at "
            "least as strong; otherwise prefer day 0."
        ),
    }
    (args.output_dir / "selection.json").write_text(
        json.dumps(selection, indent=2) + "\n", encoding="utf-8"
    )
    for row in ranking:
        print(
            f"last_day={row['forced_wheat_purchase_last_day']:>2}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}"
        )
    print(
        f"D=-1 minus 0: mean=${direct['mean']:+,.2f}, "
        f"median=${direct['median']:+,.2f}, "
        f"CI95=[${direct['ci95_low']:+,.2f},${direct['ci95_high']:+,.2f}], "
        f"wins/ties/losses={direct['minus_one_wins']}/"
        f"{direct['ties']}/{direct['zero_wins']}"
    )


if __name__ == "__main__":
    main()
