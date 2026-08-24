"""Economy V5: V19-aware Fertilizer-application ablation on TRAIN25."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize


BASELINE_V19_SHA256 = (
    "E5E2DEC4EF1998EB4DA7DC6E81D62E7B4C10860644400865A1A810ED2A865FC5"
)
SEED_START = 125000
SEEDS = 25


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/economy_v5_v19_no_fertilizer_train25"),
    )
    args = parser.parse_args()
    if sha256(Path("baselines/baseline_v19.py")) != BASELINE_V19_SHA256:
        raise RuntimeError("Frozen Baseline V19 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    path = args.output_dir / "fertilizer_application_false.csv"
    rows = load_rows(path)
    if rows is None:
        started = time.perf_counter()
        benchmark(
            agent_a=agent, agent_b="baseline_v19", num_seeds=SEEDS,
            csv_filename=path, workers=args.workers, seed_start=SEED_START,
            enable_fertilizer_application=False,
        )
        rows = load_rows(path)
        elapsed = time.perf_counter() - started
    else:
        elapsed = 0.0
    verify_slice(rows, SEED_START, SEEDS, "Economy V5 TRAIN25")
    result = summarize(0.0, rows, elapsed)
    result.pop("time_exponent")
    result["enable_fertilizer_application"] = False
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
        f"fertilizer=False: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, passed={result['passed']}"
    )


if __name__ == "__main__":
    main()
