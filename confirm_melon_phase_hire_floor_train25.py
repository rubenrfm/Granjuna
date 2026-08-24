"""Worker V2 TRAIN25 confirmation for floors 7 and 8 only."""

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


FLOORS = (7, 8)
REUSED_SEED_START = 1000
REUSED_SEEDS = 12
NEW_SEED_START = 1012
NEW_SEEDS = 13
FULL_SEEDS = 25
EXPECTED_HASHES = {
    7: "F54F6929D8EF1F8A14586F84F04D9B95EE804C8A7F5F9A00D0ACA4651BDBD1AF",
    8: "9F230633294DE754F68558A10165FE3ADAD48497944CD421ACDFACEF3DE633D9",
}
EXPECTED_TRAIN12 = {
    7: {
        "paired_margin_mean": 9440.333333333334,
        "paired_trimmed_mean": 9427.1,
        "paired_margin_median": 9240.25,
        "lcb95": 8008.86018239103,
        "positive_seeds": 12,
        "negative_seeds": 0,
        "neutral_seeds": 0,
    },
    8: {
        "paired_margin_mean": 8823.375,
        "paired_trimmed_mean": 8890.2,
        "paired_margin_median": 9448.5,
        "lcb95": 7918.530897482133,
        "positive_seeds": 12,
        "negative_seeds": 0,
        "neutral_seeds": 0,
    },
}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def normalize_row(row):
    normalized = {field: row[field] for field in BASE_RESULT_FIELDS}
    normalized["seed"] = int(normalized["seed"])
    normalized["seat_a"] = int(normalized["seat_a"])
    for field in (
        "reward_a",
        "reward_b",
        "margin",
        "final_money_a",
        "final_money_b",
        "final_shed_count_a",
        "final_shed_count_b",
        "final_shed_spot_value_a",
        "final_shed_spot_value_b",
    ):
        normalized[field] = float(normalized[field])
    return normalized


def load_base_rows(path):
    if not path.is_file():
        return None
    with path.open(newline="", encoding="utf-8") as file:
        raw_rows = list(csv.DictReader(file))
    if not raw_rows or not set(BASE_RESULT_FIELDS).issubset(raw_rows[0]):
        raise ValueError(f"Esquema base incompatible: {path}")
    return [normalize_row(row) for row in raw_rows]


def verify_slice(rows, seed_start, num_seeds, label):
    expected = set(range(seed_start, seed_start + num_seeds))
    if len(rows) != num_seeds * 2:
        raise ValueError(f"{label}: esperaba {num_seeds * 2} filas")
    seen = {(row["seed"], row["seat_a"]) for row in rows}
    expected_pairs = {(seed, seat) for seed in expected for seat in (0, 1)}
    if seen != expected_pairs:
        raise ValueError(f"{label}: seeds/asientos incompatibles")


def verify_reused(floor, path, rows):
    if sha256(path) != EXPECTED_HASHES[floor]:
        raise ValueError(f"floor={floor}: SHA-256 del TRAIN12 no coincide")
    verify_slice(rows, REUSED_SEED_START, REUSED_SEEDS, f"floor={floor} TRAIN12")
    actual = summarize(2.10, rows, 0.0, source="reused-verified")
    for field, expected in EXPECTED_TRAIN12[floor].items():
        value = actual[field]
        if isinstance(expected, float):
            if not math.isclose(value, expected, rel_tol=0.0, abs_tol=1e-9):
                raise ValueError(
                    f"floor={floor}: {field} no coincide ({value} != {expected})"
                )
        elif value != expected:
            raise ValueError(
                f"floor={floor}: {field} no coincide ({value} != {expected})"
            )


def load_elapsed(path):
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as file:
        return {
            int(row["melon_phase_hire_floor"]): float(row["new_elapsed_seconds"])
            for row in csv.DictReader(file)
        }


def strong(result):
    return (
        result["lcb95"] > 0
        and result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
    )


def select_candidate(results_by_floor, direct):
    strong7 = strong(results_by_floor[7])
    strong8 = strong(results_by_floor[8])
    if strong7 and strong8 and direct["ci95_low"] > 0:
        return 7, "direct_ci_favors_7"
    if strong7 and strong8 and direct["ci95_high"] < 0:
        return 8, "direct_ci_favors_8"
    if strong7 and not strong8:
        return 7, "only_7_remains_strong"
    if strong8 and not strong7:
        return 8, "only_8_remains_strong"
    if strong7 and strong8:
        return 7, "preregistered_plateau_tiebreak"
    return None, "no_candidate_meets_preregistered_rule"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--reuse-dir",
        type=Path,
        default=Path("benchmarks/worker_v2_melon_phase_hire_floor_upper_train12"),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/worker_v2_melon_phase_hire_floor_train25"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    prior_elapsed = load_elapsed(args.output_dir / "ranking.csv")

    full_rows_by_floor = {}
    elapsed_by_floor = {}
    source_by_floor = {}
    for floor in FLOORS:
        reused_path = args.reuse_dir / f"floor_{floor}.csv"
        reused_rows = load_base_rows(reused_path)
        if reused_rows is None:
            raise ValueError(f"Falta el TRAIN12 reutilizable para floor={floor}")
        verify_reused(floor, reused_path, reused_rows)
        print(f"floor={floor}: TRAIN12 verificado por SHA, seeds y metricas")

        new_path = args.output_dir / f"floor_{floor}_seeds_1012_1024.csv"
        new_rows = load_base_rows(new_path)
        if new_rows is None:
            started_at = time.perf_counter()
            benchmark_rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v4",
                num_seeds=NEW_SEEDS,
                csv_filename=new_path,
                workers=args.workers,
                seed_start=NEW_SEED_START,
                time_exponent=2.10,
                early_hire_floor=1,
                melon_phase_hire_floor=floor,
                first_expansion_min_day=0,
                first_expansion_min_productive_tiles=0,
                enable_goose_branch=False,
                enable_third_quadrant=False,
                collect_land_diagnostics=False,
                collect_worker_diagnostics=False,
                telemetry_filename=None,
            )
            new_rows = [normalize_row(row) for row in benchmark_rows]
            elapsed_by_floor[floor] = time.perf_counter() - started_at
            source_by_floor[floor] = "12_reused_13_executed"
        else:
            elapsed_by_floor[floor] = prior_elapsed.get(floor, 0.0)
            source_by_floor[floor] = "25_reused"
            print(f"floor={floor}: reutilizando seeds 1012-1024 ya verificadas")
        verify_slice(new_rows, NEW_SEED_START, NEW_SEEDS, f"floor={floor} extension")

        full_rows = sorted(
            reused_rows + new_rows,
            key=lambda row: (row["seed"], row["seat_a"]),
        )
        verify_slice(full_rows, REUSED_SEED_START, FULL_SEEDS, f"floor={floor} TRAIN25")
        full_rows_by_floor[floor] = full_rows
        write_csv(args.output_dir / f"floor_{floor}_train25.csv", full_rows)

    results = []
    results_by_floor = {}
    for floor in FLOORS:
        result = summarize(
            2.10,
            full_rows_by_floor[floor],
            elapsed_by_floor[floor],
            source=source_by_floor[floor],
        )
        result.pop("time_exponent")
        result["melon_phase_hire_floor"] = floor
        result["new_seeds_executed"] = NEW_SEEDS
        result["reused_seeds"] = REUSED_SEEDS
        result["new_elapsed_seconds"] = elapsed_by_floor[floor]
        results.append(result)
        results_by_floor[floor] = result

    direct_rows, direct = direct_comparison(
        7.0, full_rows_by_floor[7], 8.0, full_rows_by_floor[8]
    )
    selected, reason = select_candidate(results_by_floor, direct)
    selection = {
        "selected_floor": selected if selected is not None else "",
        "reason": reason,
        "floor_7_strong": strong(results_by_floor[7]),
        "floor_8_strong": strong(results_by_floor[8]),
        **direct,
    }

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    write_csv(args.output_dir / "direct_comparison_by_seed.csv", direct_rows)
    write_csv(args.output_dir / "direct_comparison_summary.csv", [direct])
    with (args.output_dir / "selection.json").open("w", encoding="utf-8") as file:
        json.dump(selection, file, ensure_ascii=False, indent=2)
        file.write("\n")

    print()
    print("WORKER V2 TRAIN25")
    for result in results:
        floor = result["melon_phase_hire_floor"]
        signs = (
            f"{result['positive_seeds']}/{result['negative_seeds']}/"
            f"{result['neutral_seeds']}"
        )
        print(
            f"floor={floor}: mean=${result['paired_margin_mean']:+,.2f}, "
            f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
            f"median=${result['paired_margin_median']:+,.2f}, "
            f"LCB95=${result['lcb95']:+,.2f}, signs={signs}"
        )
    print(
        f"D=PM(7)-PM(8): mean=${direct['mean_difference']:+,.2f}, "
        f"median=${direct['median_difference']:+,.2f}, "
        f"CI95=[${direct['ci95_low']:+,.2f}, ${direct['ci95_high']:+,.2f}], "
        f"7/ties/8={direct['left_wins']}/{direct['ties']}/{direct['right_wins']}"
    )
    print(f"Seleccion pre-registrada: floor={selected} ({reason})")


if __name__ == "__main__":
    main()
