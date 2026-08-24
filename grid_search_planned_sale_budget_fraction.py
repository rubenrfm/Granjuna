"""Market V2: credit queued sales when planning later same-turn purchases."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import sha256
from grid_search_first_expansion_productive import load_rows, write_csv
from grid_search_late_cows import paired_by_seed
from grid_search_time_exponent import summarize


BASELINE_V19_SHA256 = (
    "E5E2DEC4EF1998EB4DA7DC6E81D62E7B4C10860644400865A1A810ED2A865FC5"
)
FRACTIONS = (0.0, 0.25, 0.5, 0.75, 1.0)
CONTROL = 0.0


def label(value):
    return str(value).replace(".", "p")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=122000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--fractions", type=float, nargs="+", default=FRACTIONS)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/market_v2_sale_credit_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.fractions or any(
        value < 0 or value > 1 for value in args.fractions
    ):
        raise ValueError("Grid must contain control 0 and remain within [0, 1]")
    if sha256(Path("baselines/baseline_v19.py")) != BASELINE_V19_SHA256:
        raise RuntimeError("Frozen Baseline V19 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for fraction in args.fractions:
        path = args.output_dir / f"sale_credit_{label(fraction)}.csv"
        rows = load_rows(path, args.seed_start, args.seeds)
        if rows is None:
            started = time.perf_counter()
            rows = benchmark(
                agent_a=agent, agent_b="baseline_v19", num_seeds=args.seeds,
                csv_filename=path, workers=args.workers,
                seed_start=args.seed_start,
                planned_sale_budget_fraction=fraction,
            )
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(fraction, rows, elapsed, source=source)
        result.pop("time_exponent")
        result["planned_sale_budget_fraction"] = fraction
        result["passed_train_filter"] = (
            fraction != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if fraction == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Sale-credit fraction 0 failed exact V19 control")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Market V2 planned-sale budget credit",
            "train_seed_range": [
                args.seed_start, args.seed_start + args.seeds - 1,
            ],
            "control": CONTROL,
            "rule": (
                "Changed value needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Full credit 1.0 is the natural upper boundary."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8"
    )
    for row in results:
        print(
            f"fraction={row['planned_sale_budget_fraction']:.2f}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, passed={row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
