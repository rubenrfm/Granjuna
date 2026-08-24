"""Worker V2 Validation: floor 7 only on virgin seeds 9000–9049."""

import argparse
import csv
import hashlib
import json
import time
from pathlib import Path

from agent import agent
from benchmark import BASE_RESULT_FIELDS, benchmark
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


FLOOR = 7
SEED_START = 9000
NUM_SEEDS = 50
FROZEN_SHA256 = "72CBCEF645736C2A3E3423FF3BC4FC823EB2A32052E97EF391A17DFCC227E2A8"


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
    for field in ("reward_a", "reward_b", "margin"):
        normalized[field] = float(normalized[field])
    return normalized


def load_rows(path):
    if not path.is_file():
        return None
    with path.open(newline="", encoding="utf-8") as file:
        raw_rows = list(csv.DictReader(file))
    if not raw_rows or not set(BASE_RESULT_FIELDS).issubset(raw_rows[0]):
        raise ValueError(f"Esquema de Validation incompatible: {path}")
    return [normalize_row(row) for row in raw_rows]


def verify_rows(rows):
    expected = {
        (seed, seat)
        for seed in range(SEED_START, SEED_START + NUM_SEEDS)
        for seat in (0, 1)
    }
    actual = {(row["seed"], row["seat_a"]) for row in rows}
    if len(rows) != NUM_SEEDS * 2 or actual != expected:
        raise ValueError("Validation no contiene exactamente seeds 9000-9049 y ambos asientos")


def prior_elapsed(path):
    if not path.is_file():
        return 0.0
    with path.open(newline="", encoding="utf-8") as file:
        row = next(csv.DictReader(file))
    return float(row["elapsed_seconds"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/worker_v2_validation_floor7"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for frozen_path in (Path("baselines/baseline_v4.py"), Path("submission.py")):
        if sha256(frozen_path) != FROZEN_SHA256:
            raise ValueError(f"SHA congelado incompatible: {frozen_path}")

    raw_path = args.output_dir / "floor_7_validation_9000_9049.csv"
    rows = load_rows(raw_path)
    if rows is None:
        started_at = time.perf_counter()
        benchmark_rows = benchmark(
            agent_a=agent,
            agent_b="baseline_v4",
            num_seeds=NUM_SEEDS,
            csv_filename=raw_path,
            workers=args.workers,
            seed_start=SEED_START,
            time_exponent=2.10,
            early_hire_floor=1,
            melon_phase_hire_floor=FLOOR,
            first_expansion_min_day=0,
            first_expansion_min_productive_tiles=0,
            enable_goose_branch=False,
            enable_third_quadrant=False,
            collect_land_diagnostics=False,
            collect_worker_diagnostics=False,
            telemetry_filename=None,
        )
        rows = [normalize_row(row) for row in benchmark_rows]
        elapsed = time.perf_counter() - started_at
        source = "executed"
    else:
        elapsed = prior_elapsed(args.output_dir / "summary.csv")
        source = "reused"
        print("Reutilizando Validation floor=7 previamente verificada")
    verify_rows(rows)

    result = summarize(2.10, rows, elapsed, source=source)
    result.pop("time_exponent")
    result["melon_phase_hire_floor"] = FLOOR
    criteria = {
        "lcb95_positive": result["lcb95"] > 0,
        "paired_mean_positive": result["paired_margin_mean"] > 0,
        "trimmed_mean_positive": result["paired_trimmed_mean"] > 0,
        "paired_median_positive": result["paired_margin_median"] > 0,
        "positive_seeds_majority": (
            result["positive_seeds"] > result["negative_seeds"]
        ),
        "win_rate_above_50_percent": result["win_rate"] > 0.5,
    }
    decision = {
        "passes_validation": all(criteria.values()),
        "holdout_eligible_floor": FLOOR if all(criteria.values()) else None,
        "holdout_seed_start": 10000 if all(criteria.values()) else None,
        "holdout_num_seeds": 100 if all(criteria.values()) else None,
        "criteria": criteria,
    }
    write_csv(args.output_dir / "summary.csv", [result])
    with (args.output_dir / "decision.json").open("w", encoding="utf-8") as file:
        json.dump(decision, file, ensure_ascii=False, indent=2)
        file.write("\n")

    signs = (
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}"
    )
    print()
    print("WORKER V2 VALIDATION - FLOOR 7")
    print(f"paired mean:    ${result['paired_margin_mean']:+,.2f}")
    print(f"trimmed mean:   ${result['paired_trimmed_mean']:+,.2f}")
    print(f"paired median:  ${result['paired_margin_median']:+,.2f}")
    print(f"LCB95:          ${result['lcb95']:+,.2f}")
    print(f"signs:          {signs}")
    print(f"win rate:       {result['win_rate']:.2%}")
    print(f"passes:         {decision['passes_validation']}")


if __name__ == "__main__":
    main()
