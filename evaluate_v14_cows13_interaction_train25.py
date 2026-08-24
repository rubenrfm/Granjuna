"""Animals V13: test MAX_COWS=13 under V14's late worker floor 7."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V14_SHA256 = "713D41964CE8B718D90DEEBB06E227EE3F563A5DD0DD303BF38B0633C370F4A5"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v13_v14_cows13_interaction_train25"),
    )
    args = parser.parse_args()
    if sha256(Path("baselines/baseline_v14.py")) != BASELINE_V14_SHA256:
        raise RuntimeError("Frozen Baseline V14 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = args.output_dir / "max_cows_13.csv"
    rows = load_rows(csv_path)
    if rows is None:
        started = time.perf_counter()
        rows = benchmark(
            agent_a=agent,
            agent_b="baseline_v14",
            num_seeds=25,
            csv_filename=csv_path,
            workers=args.workers,
            seed_start=71000,
            max_cows=13,
            telemetry_filename=None,
        )
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0
    verify_slice(rows, 71000, 25, "Animals V13 TRAIN25")
    result = summarize(13.0, rows, elapsed)
    result.pop("time_exponent")
    result["max_cows"] = 13
    result["passed"] = (
        result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
    )
    write_csv(args.output_dir / "summary.csv", [result])
    (args.output_dir / "selection.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"cows=13: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, winrate={result['win_rate']:.2%}, "
        f"passed={result['passed']}"
    )


if __name__ == "__main__":
    main()
