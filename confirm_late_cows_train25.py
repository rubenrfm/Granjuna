"""Animals V2B TRAIN25 confirmation for Cow capacities 5 and 8 only."""

import argparse
import csv
import hashlib
import json
import math
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import BASE_RESULT_FIELDS, benchmark
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import direct_comparison, summarize


TARGETS = (5, 8)
REUSED_SEED_START = 14000
REUSED_SEEDS = 12
NEW_SEED_START = 14012
NEW_SEEDS = 13
FULL_SEEDS = 25
EXPECTED_HASHES = {
    5: "02FBD6229C3D21A34E49F119901720F946E15FD56903C5535D53A1E037FCB43F",
    8: "38E3827F3EEB5A334BB378E83B17396571BBAD072D18D887D1BAB24E77B85CED",
}
EXPECTED_TRAIN12 = {
    5: {
        "paired_margin_mean": 5566.916666666667,
        "paired_trimmed_mean": 5769.6,
        "paired_margin_median": 6749.0,
        "lcb95": 3715.4774627403394,
        "positive_seeds": 11,
        "negative_seeds": 1,
        "neutral_seeds": 0,
    },
    8: {
        "paired_margin_mean": 5503.708333333333,
        "paired_trimmed_mean": 5576.1,
        "paired_margin_median": 6186.75,
        "lcb95": 3324.3060980244295,
        "positive_seeds": 11,
        "negative_seeds": 1,
        "neutral_seeds": 0,
    },
}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def normalize_row(row):
    normalized = {field: row[field] for field in BASE_RESULT_FIELDS}
    normalized["seed"] = int(normalized["seed"])
    normalized["seat_a"] = int(normalized["seat_a"])
    for field in (
        "reward_a", "reward_b", "margin", "final_money_a", "final_money_b",
        "final_shed_count_a", "final_shed_count_b", "final_shed_spot_value_a",
        "final_shed_spot_value_b",
    ):
        normalized[field] = float(normalized[field])
    return normalized


def load_rows(path):
    if not path.is_file():
        return None
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or not set(BASE_RESULT_FIELDS).issubset(rows[0]):
        raise ValueError(f"Incompatible benchmark schema: {path}")
    return [normalize_row(row) for row in rows]


def verify_slice(rows, seed_start, seeds, label):
    expected = {
        (seed, seat)
        for seed in range(seed_start, seed_start + seeds)
        for seat in (0, 1)
    }
    actual = {(row["seed"], row["seat_a"]) for row in rows}
    if len(rows) != seeds * 2 or actual != expected:
        raise ValueError(f"{label}: incompatible seed/seat coverage")


def verify_reused(target, path, rows):
    if sha256(path) != EXPECTED_HASHES[target]:
        raise ValueError(f"MAX_COWS={target}: TRAIN12 SHA-256 mismatch")
    verify_slice(rows, REUSED_SEED_START, REUSED_SEEDS, f"cows={target} TRAIN12")
    actual = summarize(float(target), rows, 0.0, source="reused-verified")
    for field, expected in EXPECTED_TRAIN12[target].items():
        value = actual[field]
        if isinstance(expected, float):
            if not math.isclose(value, expected, rel_tol=0.0, abs_tol=1e-9):
                raise ValueError(f"cows={target}: {field} mismatch")
        elif value != expected:
            raise ValueError(f"cows={target}: {field} mismatch")


def strong(result):
    return (
        result["lcb95"] > 0
        and result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
    )


def select_candidate(by_target, direct):
    strong5, strong8 = strong(by_target[5]), strong(by_target[8])
    if strong5 and strong8 and direct["ci95_low"] > 0:
        return 5, "direct_ci_favors_5"
    if strong5 and strong8 and direct["ci95_high"] < 0:
        return 8, "direct_ci_favors_8"
    if strong5 and not strong8:
        return 5, "only_5_remains_strong"
    if strong8 and not strong5:
        return 8, "only_8_remains_strong"
    if strong5 and strong8:
        return 5, "preregistered_minimum_capacity_tiebreak"
    return None, "no_candidate_meets_preregistered_rule"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir", type=Path,
        default=Path("benchmarks/animals_v2b_logistics_cows_train12"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v2b_logistics_cows_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    full_by_target = {}
    elapsed_by_target = {}
    for target in TARGETS:
        reused_path = args.reuse_dir / f"max_cows_{target}.csv"
        reused = load_rows(reused_path)
        if reused is None:
            raise ValueError(f"Missing reusable TRAIN12 for MAX_COWS={target}")
        verify_reused(target, reused_path, reused)
        print(f"MAX_COWS={target}: TRAIN12 verified by SHA and metrics")

        new_path = args.output_dir / f"max_cows_{target}_seeds_14012_14024.csv"
        new_rows = load_rows(new_path)
        if new_rows is None:
            started = time.perf_counter()
            raw = benchmark(
                agent_a=agent,
                agent_b="baseline_v5",
                num_seeds=NEW_SEEDS,
                csv_filename=new_path,
                workers=args.workers,
                seed_start=NEW_SEED_START,
                max_cows=target,
                telemetry_filename=None,
            )
            new_rows = [normalize_row(row) for row in raw]
            elapsed_by_target[target] = time.perf_counter() - started
        else:
            elapsed_by_target[target] = 0.0
            print(f"MAX_COWS={target}: reusing verified 14012-14024 slice")
        verify_slice(new_rows, NEW_SEED_START, NEW_SEEDS, f"cows={target} extension")

        full_rows = sorted(reused + new_rows, key=lambda row: (row["seed"], row["seat_a"]))
        verify_slice(full_rows, REUSED_SEED_START, FULL_SEEDS, f"cows={target} TRAIN25")
        full_by_target[target] = full_rows
        write_csv(args.output_dir / f"max_cows_{target}_train25.csv", full_rows)

    results, by_target = [], {}
    for target in TARGETS:
        result = summarize(float(target), full_by_target[target], elapsed_by_target[target])
        result.pop("time_exponent")
        result["max_cows"] = target
        result["reused_seeds"] = REUSED_SEEDS
        result["new_seeds"] = NEW_SEEDS
        results.append(result)
        by_target[target] = result

    direct_rows, direct = direct_comparison(5.0, full_by_target[5], 8.0, full_by_target[8])
    selected, reason = select_candidate(by_target, direct)
    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    write_csv(args.output_dir / "direct_comparison_by_seed.csv", direct_rows)
    write_csv(args.output_dir / "direct_comparison_summary.csv", [direct])
    (args.output_dir / "selection.json").write_text(
        json.dumps({"selected_max_cows": selected, "reason": reason, **direct}, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nANIMALS V2B TRAIN25")
    for result in results:
        signs = f"{result['positive_seeds']}/{result['negative_seeds']}/{result['neutral_seeds']}"
        print(
            f"cows={result['max_cows']}: mean=${result['paired_margin_mean']:+,.2f}, "
            f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
            f"median=${result['paired_margin_median']:+,.2f}, "
            f"LCB95=${result['lcb95']:+,.2f}, signs={signs}"
        )
    print(
        f"D=PM(5)-PM(8): mean=${direct['mean_difference']:+,.2f}, "
        f"median=${direct['median_difference']:+,.2f}, "
        f"CI95=[${direct['ci95_low']:+,.2f}, ${direct['ci95_high']:+,.2f}], "
        f"5/ties/8={direct['left_wins']}/{direct['ties']}/{direct['right_wins']}"
    )
    print(f"Pre-registered selection: MAX_COWS={selected} ({reason})")


if __name__ == "__main__":
    main()
