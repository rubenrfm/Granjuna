"""Scheduler V2 TRAIN grid: vary only the on-target execution bonus."""

import argparse
import json
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_first_expansion_productive import load_rows, write_csv
from grid_search_late_cows import paired_by_seed
from grid_search_time_exponent import summarize


BONUSES = (0, 50, 100, 150, 200, 300, 500)


def mean(values):
    return statistics.mean(values) if values else 0.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=104000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--bonuses", type=int, nargs="+", default=BONUSES)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/scheduler_v2_on_target_bonus_train12"),
    )
    args = parser.parse_args()
    if 150 not in args.bonuses or any(value < 0 for value in args.bonuses):
        raise ValueError("Grid must contain exact V17 control 150 and no negatives")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for bonus in args.bonuses:
        path = args.output_dir / f"bonus_{bonus}.csv"
        rows = load_rows(path, args.seed_start, args.seeds)
        if rows is None:
            started = time.perf_counter()
            rows = benchmark(
                agent_a=agent, agent_b="baseline_v17", num_seeds=args.seeds,
                csv_filename=path, workers=args.workers,
                seed_start=args.seed_start, task_on_target_bonus=bonus,
                collect_land_diagnostics=True,
            )
            elapsed = time.perf_counter() - started
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(float(bonus), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["task_on_target_bonus"] = bonus
        result["candidate_move_mean"] = mean(
            [float(row["move_actions_a"]) for row in rows]
        )
        result["baseline_move_mean"] = mean(
            [float(row["move_actions_b"]) for row in rows]
        )
        result["move_delta_mean"] = (
            result["candidate_move_mean"] - result["baseline_move_mean"]
        )
        result["passed_train_filter"] = (
            bonus != 150
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if bonus == 150 and any(paired_by_seed(rows).values()):
            raise RuntimeError("On-target bonus 150 failed exact V17 reproduction")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Scheduler V2 on-target execution bonus",
            "train_seed_range": [
                args.seed_start, args.seed_start + args.seeds - 1,
            ],
            "control": 150,
            "rule": (
                "Changed value needs positive paired mean, trimmed mean and "
                "median, with positive signs exceeding negative. LCB95>0 is "
                "strong. Extend only if a boundary wins robustly."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8"
    )
    for row in results:
        print(
            f"bonus={row['task_on_target_bonus']:>3}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, moves="
            f"{row['candidate_move_mean']:.1f} "
            f"({row['move_delta_mean']:+.1f}), "
            f"passed={row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
