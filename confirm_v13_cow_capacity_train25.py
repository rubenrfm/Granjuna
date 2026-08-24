"""Animals V12 TRAIN25 confirmation for MAX_COWS 13 and 14."""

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


TARGETS = (13, 14)
HASHES = {
    13: "C4BEF8091A66705C0FD1B340F8B6153A2B5401B2000D5DEF154D5D709324F0A8",
    14: "A17C751249463F9094DF796EB7D6864459831B1BB4724BEA4553223C6A0CD657",
}
EXPECTED = {
    13: (2496.5416666666665, 2740.25, 2926.0, 1533.8369361714178, 11, 1, 0),
    14: (1261.9583333333333, 1373.35, 1951.75, -276.6422410207706, 7, 5, 0),
}
FIELDS = (
    "paired_margin_mean", "paired_trimmed_mean", "paired_margin_median",
    "lcb95", "positive_seeds", "negative_seeds", "neutral_seeds",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/animals_v12_v13_cow_capacity_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v12_v13_cow_capacity_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    full = {}
    results = {}
    for target in TARGETS:
        old_path = args.reuse_dir / f"max_cows_{target}.csv"
        old = load_rows(old_path)
        if old is None or sha256(old_path) != HASHES[target]:
            raise ValueError(f"Invalid locked capacity {target}")
        verify_slice(old, 65000, 12, f"cows={target} TRAIN12")
        check = summarize(float(target), old, 0)
        for field, expected in zip(FIELDS, EXPECTED[target]):
            actual = check[field]
            if isinstance(expected, float):
                if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                    raise ValueError(f"cows={target} mismatch for {field}")
            elif actual != expected:
                raise ValueError(f"cows={target} mismatch for {field}")

        new_path = args.output_dir / f"max_cows_{target}_seeds_65012_65024.csv"
        new = load_rows(new_path)
        if new is None:
            started = time.perf_counter()
            new = benchmark(
                agent_a=agent,
                agent_b="baseline_v13",
                num_seeds=13,
                csv_filename=new_path,
                workers=args.workers,
                seed_start=65012,
                max_cows=target,
                early_cow_capacity=8,
                cow_full_capacity_day=15,
                cow_branch_min_day=6,
                telemetry_filename=None,
            )
            elapsed = time.perf_counter() - started
        else:
            elapsed = 0
        verify_slice(new, 65012, 13, f"cows={target} extension")
        full[target] = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
        verify_slice(full[target], 65000, 25, f"cows={target} TRAIN25")
        write_csv(args.output_dir / f"max_cows_{target}_train25.csv", full[target])
        result = summarize(float(target), full[target], elapsed)
        result.pop("time_exponent")
        result["max_cows"] = target
        results[target] = result

    detail, direct = direct_comparison(13.0, full[13], 14.0, full[14])
    s13, s14 = strong(results[13]), strong(results[14])
    if s13 and s14 and direct["ci95_low"] > 0:
        selected, reason = 13, "direct_ci_favors_13"
    elif s13 and s14 and direct["ci95_high"] < 0:
        selected, reason = 14, "direct_ci_favors_14"
    elif s13 and not s14:
        selected, reason = 13, "only_13_strong"
    elif s14 and not s13:
        selected, reason = 14, "only_14_strong"
    elif s13 and s14:
        selected, reason = 13, "preregistered_lower_capacity_tiebreak"
    else:
        selected, reason = None, "no_strong_candidate"

    write_csv(
        args.output_dir / "ranking.csv",
        sorted(results.values(), key=lambda row: row["paired_margin_mean"], reverse=True),
    )
    write_csv(args.output_dir / "direct_comparison_by_seed.csv", detail)
    write_csv(args.output_dir / "direct_comparison_summary.csv", [direct])
    (args.output_dir / "selection.json").write_text(
        json.dumps({"selected_max_cows": selected, "reason": reason, **direct}, indent=2)
        + "\n",
        encoding="utf-8",
    )
    for target, result in results.items():
        print(
            f"cows={target}: mean=${result['paired_margin_mean']:+,.2f}, "
            f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
            f"median=${result['paired_margin_median']:+,.2f}, "
            f"LCB95=${result['lcb95']:+,.2f}, signs="
            f"{result['positive_seeds']}/{result['negative_seeds']}/"
            f"{result['neutral_seeds']}"
        )
    print(
        f"D=PM(13)-PM(14): mean=${direct['mean_difference']:+,.2f}, "
        f"CI95=[${direct['ci95_low']:+,.2f},${direct['ci95_high']:+,.2f}], "
        f"13/ties/14={direct['left_wins']}/{direct['ties']}/{direct['right_wins']}; "
        f"selected={selected} ({reason})"
    )


if __name__ == "__main__":
    main()
