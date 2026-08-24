"""Animals V23: tune when V29 expands from eight to sixteen Cows."""

import argparse
import json
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import sha256
from grid_search_late_cows import load_rows, paired_by_seed, write_csv
from grid_search_time_exponent import summarize


BASELINE_V29_SHA256 = (
    "D6BFD907FE68DC5E12567D3422C38D954EC3CAD8F7D1A403C756CD8965560F43"
)
FULL_CAPACITY_DAYS = (12, 13, 14, 15, 16, 17, 18)
CONTROL = 15


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=188000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--days", type=int, nargs="+", default=FULL_CAPACITY_DAYS)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v23_v29_cow_full_day_train12"),
    )
    args = parser.parse_args()
    if CONTROL not in args.days or any(day < 6 for day in args.days):
        raise ValueError("Grid must include exact V29 control day 15 and days >= 6")
    if sha256(Path("baselines/baseline_v29.py")) != BASELINE_V29_SHA256:
        raise RuntimeError("Frozen Baseline V29 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for day in args.days:
        csv_path = args.output_dir / f"full_capacity_day_{day}.csv"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        if rows is None:
            rows = benchmark(
                agent_a=agent, agent_b="baseline_v29",
                num_seeds=args.seeds, csv_filename=csv_path,
                telemetry_filename=None, workers=args.workers,
                seed_start=args.seed_start, cow_full_capacity_day=day,
            )
            source = "executed"
        else:
            source = "reused"
        result = summarize(float(day), rows, 0, source=source)
        result.pop("time_exponent")
        result["cow_full_capacity_day"] = day
        result["passed_train_filter"] = (
            day != CONTROL
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if day == CONTROL and any(paired_by_seed(rows).values()):
            raise RuntimeError("Full-capacity day 15 failed exact V29 reproduction")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Animals V23 V29-aware Cow full-capacity day",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": CONTROL,
            "rule": (
                "Changed day needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Resolve neighbors before TRAIN25."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for row in results:
        print(
            f"day={row['cow_full_capacity_day']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, WR={row['win_rate']:.2%}, "
            f"passed={row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
