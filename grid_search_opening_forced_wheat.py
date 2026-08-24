"""Opening V1: isolate the last day of forced Wheat seed purchases."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_early_hire_floor import write_csv
from grid_search_late_cows import load_rows, paired_by_seed
from grid_search_time_exponent import summarize


LAST_DAYS = (-1, 0, 1, 2, 3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=92000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--last-days", type=int, nargs="+", default=LAST_DAYS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/opening_v1_forced_wheat_train12"),
    )
    args = parser.parse_args()
    if 3 not in args.last_days or any(value < -1 for value in args.last_days):
        raise ValueError("Grid must include exact V15 control day 3")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for last_day in args.last_days:
        label = "none" if last_day == -1 else str(last_day)
        path = args.output_dir / f"forced_wheat_last_day_{label}.csv"
        rows = load_rows(path, args.seed_start, args.seeds)
        if rows is None:
            started = time.perf_counter()
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v15",
                num_seeds=args.seeds,
                csv_filename=path,
                workers=args.workers,
                seed_start=args.seed_start,
                forced_wheat_purchase_last_day=last_day,
                collect_worker_diagnostics=True,
                worker_diagnostics_max_day=5,
            )
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(float(last_day), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["forced_wheat_purchase_last_day"] = last_day
        result["passed_train_filter"] = (
            last_day != 3
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if last_day == 3 and any(paired_by_seed(rows).values()):
            raise RuntimeError("Control day 3 failed exact V15 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    selection = {
        "family": "Opening V1 forced Wheat purchase composition",
        "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
        "control": 3,
        "selection_rule": (
            "Changed value must have positive paired mean, trimmed mean and "
            "median with positive seeds exceeding negative seeds. LCB95>0 is "
            "strong. A winning boundary is closed at -1; advance at most the "
            "best robust candidate and a close neighbor to TRAIN25."
        ),
        "ranking": results,
    }
    (args.output_dir / "selection.json").write_text(
        json.dumps(selection, indent=2) + "\n", encoding="utf-8"
    )
    for row in results:
        print(
            f"last_day={row['forced_wheat_purchase_last_day']:>2}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, passed={row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
