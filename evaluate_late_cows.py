"""Locked Animals V2B Validation/Holdout evaluator for MAX_COWS=5."""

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


MAX_COWS = 5
FROZEN_V5_SHA256 = "E404738E4854ECC550C9D0BCBB3EB49F71C36B92BC8A3AE4C7B1A7976124CE55"
STAGES = {
    "validation": (15000, 50),
    "holdout": (16000, 100),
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
    for field in ("reward_a", "reward_b", "margin"):
        normalized[field] = float(normalized[field])
    return normalized


def load_rows(path):
    if not path.is_file():
        return None
    with path.open(newline="", encoding="utf-8") as handle:
        raw = list(csv.DictReader(handle))
    if not raw or not set(BASE_RESULT_FIELDS).issubset(raw[0]):
        raise ValueError(f"Incompatible benchmark schema: {path}")
    return [normalize_row(row) for row in raw]


def verify_rows(rows, seed_start, seeds, stage):
    expected = {
        (seed, seat)
        for seed in range(seed_start, seed_start + seeds)
        for seat in (0, 1)
    }
    actual = {(row["seed"], row["seat_a"]) for row in rows}
    if len(rows) != seeds * 2 or actual != expected:
        raise ValueError(f"{stage}: incompatible seed/seat coverage")


def assert_holdout_is_open():
    decision_path = Path("benchmarks/animals_v2b_cows5_validation/decision.json")
    if not decision_path.is_file():
        raise ValueError("Holdout is closed: Validation decision is missing")
    decision = json.loads(decision_path.read_text(encoding="utf-8"))
    if not decision.get("passes_validation"):
        raise ValueError("Holdout is closed: Validation did not pass every criterion")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    seed_start, seeds = STAGES[args.stage]
    if args.stage == "holdout":
        assert_holdout_is_open()

    for frozen in (Path("baselines/baseline_v5.py"), Path("submission.py")):
        if sha256(frozen) != FROZEN_V5_SHA256:
            raise ValueError(f"Frozen V5 SHA-256 mismatch: {frozen}")

    output_dir = Path(f"benchmarks/animals_v2b_cows5_{args.stage}")
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_path = output_dir / f"max_cows_5_{args.stage}_{seed_start}_{seed_start + seeds - 1}.csv"
    rows = load_rows(raw_path)
    if rows is None:
        started = time.perf_counter()
        raw = benchmark(
            agent_a=agent,
            agent_b="baseline_v5",
            num_seeds=seeds,
            csv_filename=raw_path,
            workers=args.workers,
            seed_start=seed_start,
            max_cows=MAX_COWS,
            telemetry_filename=None,
        )
        rows = [normalize_row(row) for row in raw]
        elapsed = time.perf_counter() - started
        source = "executed"
    else:
        elapsed = 0.0
        source = "reused"
    verify_rows(rows, seed_start, seeds, args.stage)

    result = summarize(float(MAX_COWS), rows, elapsed, source=source)
    result.pop("time_exponent")
    result["max_cows"] = MAX_COWS
    criteria = {
        "lcb95_positive": result["lcb95"] > 0,
        "paired_mean_positive": result["paired_margin_mean"] > 0,
        "trimmed_mean_positive": result["paired_trimmed_mean"] > 0,
        "paired_median_positive": result["paired_margin_median"] > 0,
        "positive_seeds_majority": result["positive_seeds"] > result["negative_seeds"],
        "win_rate_above_50_percent": result["win_rate"] > 0.5,
    }
    passes = all(criteria.values())
    decision = {
        f"passes_{args.stage}": passes,
        "max_cows": MAX_COWS,
        "criteria": criteria,
    }
    write_csv(output_dir / "summary.csv", [result])
    (output_dir / "decision.json").write_text(
        json.dumps(decision, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    signs = f"{result['positive_seeds']}/{result['negative_seeds']}/{result['neutral_seeds']}"
    print(f"\nANIMALS V2B {args.stage.upper()} — MAX_COWS=5")
    print(f"paired mean:   ${result['paired_margin_mean']:+,.2f}")
    print(f"trimmed mean:  ${result['paired_trimmed_mean']:+,.2f}")
    print(f"paired median: ${result['paired_margin_median']:+,.2f}")
    print(f"LCB95:         ${result['lcb95']:+,.2f}")
    print(f"signs:         {signs}")
    print(f"win rate:      {result['win_rate']:.2%}")
    print(f"passes:        {passes}")


if __name__ == "__main__":
    main()
