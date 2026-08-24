"""Animals V10 TRAIN25 confirmation for early Cow capacities 8 and 10."""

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


TARGETS = (8, 10)
HASHES = {
    8: "C3417207958E1FBB25E2230D3550615FC7BD692AFAD56F8FD1D1CA0AC3E41558",
    10: "8C4F15D9A588F50AA419489FC212CE5DF69DA5A7907E25BE891674C0A09D1BA6",
}
EXPECTED = {
    8: (2484.7083333333335, 2484.6, 3825.75, -1955.5275879147907, 10, 2, 0),
    10: (2326.875, 2487.5, 3691.5, -246.03086651832155, 9, 3, 0),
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
        default=Path("benchmarks/animals_v10_staged_early_cows_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v10_staged_early_cows_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    full = {}
    results = {}
    for target in TARGETS:
        old_path = args.reuse_dir / f"early_cows_{target}.csv"
        old = load_rows(old_path)
        if old is None or sha256(old_path) != HASHES[target]:
            raise ValueError(f"Invalid locked early capacity {target}")
        verify_slice(old, 59000, 12, f"early={target} TRAIN12")
        check = summarize(float(target), old, 0)
        for field, expected in zip(FIELDS, EXPECTED[target]):
            actual = check[field]
            if isinstance(expected, float):
                if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9):
                    raise ValueError(f"early={target} mismatch for {field}")
            elif actual != expected:
                raise ValueError(f"early={target} mismatch for {field}")

        new_path = args.output_dir / f"early_cows_{target}_seeds_59012_59024.csv"
        new = load_rows(new_path)
        if new is None:
            started = time.perf_counter()
            new = benchmark(
                agent_a=agent, agent_b="baseline_v11", num_seeds=13,
                csv_filename=new_path, workers=args.workers, seed_start=59012,
                cow_branch_min_day=6, early_cow_capacity=target,
                telemetry_filename=None,
            )
            elapsed = time.perf_counter() - started
        else:
            elapsed = 0
        verify_slice(new, 59012, 13, f"early={target} extension")
        full[target] = sorted(old + new, key=lambda row: (row["seed"], row["seat_a"]))
        verify_slice(full[target], 59000, 25, f"early={target} TRAIN25")
        write_csv(args.output_dir / f"early_cows_{target}_train25.csv", full[target])
        result = summarize(float(target), full[target], elapsed)
        result.pop("time_exponent")
        result["early_cow_capacity"] = target
        results[target] = result

    detail, direct = direct_comparison(8.0, full[8], 10.0, full[10])
    s8, s10 = strong(results[8]), strong(results[10])
    if s8 and s10 and direct["ci95_low"] > 0:
        selected, reason = 8, "direct_ci_favors_8"
    elif s8 and s10 and direct["ci95_high"] < 0:
        selected, reason = 10, "direct_ci_favors_10"
    elif s8 and not s10:
        selected, reason = 8, "only_8_strong"
    elif s10 and not s8:
        selected, reason = 10, "only_10_strong"
    elif s8 and s10:
        selected, reason = 8, "preregistered_lower_capacity_tiebreak"
    else:
        selected, reason = None, "no_strong_candidate"

    write_csv(args.output_dir / "ranking.csv", sorted(results.values(), key=lambda row: row["paired_margin_mean"], reverse=True))
    write_csv(args.output_dir / "direct_comparison_by_seed.csv", detail)
    write_csv(args.output_dir / "direct_comparison_summary.csv", [direct])
    (args.output_dir / "selection.json").write_text(
        json.dumps({"selected_early_cow_capacity": selected, "reason": reason, **direct}, indent=2) + "\n",
        encoding="utf-8",
    )
    for target, result in results.items():
        print(
            f"early={target}: mean=${result['paired_margin_mean']:+,.2f}, "
            f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
            f"median=${result['paired_margin_median']:+,.2f}, "
            f"LCB95=${result['lcb95']:+,.2f}, signs="
            f"{result['positive_seeds']}/{result['negative_seeds']}/"
            f"{result['neutral_seeds']}"
        )
    print(
        f"D=PM(8)-PM(10): mean=${direct['mean_difference']:+,.2f}, "
        f"CI95=[${direct['ci95_low']:+,.2f},${direct['ci95_high']:+,.2f}], "
        f"8/ties/10={direct['left_wins']}/{direct['ties']}/{direct['right_wins']}; "
        f"selected={selected} ({reason})"
    )


if __name__ == "__main__":
    main()
