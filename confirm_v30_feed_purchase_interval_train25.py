"""Market V13: confirm V30 feed-purchase intervals 12 and 13 on TRAIN25."""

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


TARGETS = (12, 13)
HASHES = {
    12: "3AF6D92EFEF04D197E605F25394E85A739B2952F53B8A7AD9CECCB4A905553F6",
    13: "50B251989A64EB93A1687C3869E62C016645C3B35DED81823F87525309CC65FE",
}
EXPECTED = {
    12: (661.125, 678.15, 763.75, 382.8134406289501, 10, 2, 0),
    13: (606.0833333333334, 660.1, 718.5, 259.7229762971064, 10, 2, 0),
}


def verify_reused(target, path, rows):
    if sha256(path) != HASHES[target]:
        raise ValueError(f"interval={target}: TRAIN12 hash mismatch")
    verify_slice(rows, 200000, 12, f"interval={target} TRAIN12")
    result = summarize(float(target), rows, 0.0)
    fields = (
        "paired_margin_mean", "paired_trimmed_mean", "paired_margin_median",
        "lcb95", "positive_seeds", "negative_seeds", "neutral_seeds",
    )
    for field, expected in zip(fields, EXPECTED[target]):
        actual = result[field]
        if isinstance(expected, float):
            if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"interval={target}: {field} mismatch")
        elif actual != expected:
            raise ValueError(f"interval={target}: {field} mismatch")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/market_v13_v30_feed_purchase_interval_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v13_v30_feed_purchase_interval_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    full = {}
    elapsed = {}
    for target in TARGETS:
        reused_path = args.reuse_dir / f"interval_{target}.csv"
        reused = load_rows(reused_path)
        if reused is None:
            raise ValueError(f"Missing interval={target} TRAIN12")
        verify_reused(target, reused_path, reused)
        new_path = args.output_dir / f"interval_{target}_seeds_200012_200024.csv"
        new = load_rows(new_path)
        if new is None:
            started = time.perf_counter()
            benchmark(
                agent_a=agent, agent_b="baseline_v30", num_seeds=13,
                csv_filename=new_path, workers=args.workers,
                seed_start=200012,
                animal_feed_purchase_interval_hours=target,
            )
            new = load_rows(new_path)
            elapsed[target] = time.perf_counter() - started
        else:
            elapsed[target] = 0.0
        verify_slice(new, 200012, 13, f"interval={target} extension")
        full[target] = sorted(
            reused + new, key=lambda row: (row["seed"], row["seat_a"])
        )
        verify_slice(full[target], 200000, 25, f"interval={target} TRAIN25")
        write_csv(
            args.output_dir / f"interval_{target}_train25.csv", full[target]
        )

    results = {}
    hashes = {}
    for target in TARGETS:
        row = summarize(float(target), full[target], elapsed[target])
        row.pop("time_exponent")
        row["animal_feed_purchase_interval_hours"] = target
        results[target] = row
        hashes[target] = sha256(
            args.output_dir / f"interval_{target}_train25.csv"
        )
    direct_rows, direct = direct_comparison(
        12.0, full[12], 13.0, full[13]
    )
    if strong(results[12]) and strong(results[13]) and direct["ci95_low"] > 0:
        selected, reason = 12, "direct_ci_favors_12"
    elif strong(results[12]) and strong(results[13]) and direct["ci95_high"] < 0:
        selected, reason = 13, "direct_ci_favors_13"
    elif strong(results[12]) and not strong(results[13]):
        selected, reason = 12, "only_12_strong"
    elif strong(results[13]) and not strong(results[12]):
        selected, reason = 13, "only_13_strong"
    elif strong(results[12]) and strong(results[13]):
        selected, reason = 12, "preregistered_interval_12_tiebreak"
    else:
        selected, reason = None, "no_strong_candidate"
    write_csv(
        args.output_dir / "ranking.csv",
        sorted(results.values(), key=lambda row: row["paired_margin_mean"], reverse=True),
    )
    write_csv(args.output_dir / "direct_comparison_by_seed.csv", direct_rows)
    write_csv(args.output_dir / "direct_comparison_summary.csv", [direct])
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "selected_interval": selected,
            "reason": reason,
            "train25_sha256": hashes,
            **direct,
        }, indent=2) + "\n", encoding="utf-8"
    )
    for target in TARGETS:
        row = results[target]
        print(
            f"interval={target}: mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, sha256={hashes[target]}"
        )
    print(
        f"D=PM(12)-PM(13): mean=${direct['mean_difference']:+,.2f}, "
        f"CI95=[${direct['ci95_low']:+,.2f}, ${direct['ci95_high']:+,.2f}], "
        f"12/ties/13={direct['left_wins']}/{direct['ties']}/"
        f"{direct['right_wins']}"
    )
    print(f"Selected interval={selected} ({reason})")


if __name__ == "__main__":
    main()
