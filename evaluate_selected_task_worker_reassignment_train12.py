"""Scheduler V7 TRAIN12: reassign only V19's selected task portfolio."""

import argparse
import json
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import sha256
from grid_search_first_expansion_productive import load_rows, write_csv
from grid_search_time_exponent import summarize


BASELINE_V19_SHA256 = (
    "E5E2DEC4EF1998EB4DA7DC6E81D62E7B4C10860644400865A1A810ED2A865FC5"
)
SEED_START = 119000
SEEDS = 12


def mean(values):
    return statistics.mean(values) if values else 0.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/scheduler_v7_selected_task_workers_train12"),
    )
    args = parser.parse_args()
    if sha256(Path("baselines/baseline_v19.py")) != BASELINE_V19_SHA256:
        raise RuntimeError("Frozen Baseline V19 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    path = args.output_dir / "reoptimized_workers.csv"
    rows = load_rows(path, SEED_START, SEEDS)
    if rows is None:
        started = time.perf_counter()
        rows = benchmark(
            agent_a=agent, agent_b="baseline_v19", num_seeds=SEEDS,
            csv_filename=path, workers=args.workers, seed_start=SEED_START,
            task_distance_penalty=30, task_on_target_bonus=150,
            global_greedy_assignment=True, optimal_global_assignment=False,
            reoptimize_selected_task_workers=True,
            collect_land_diagnostics=True,
        )
        elapsed = time.perf_counter() - started
        source = "executed"
    else:
        elapsed = 0.0
        source = "reused"

    result = summarize(1.0, rows, elapsed, source=source)
    result.pop("time_exponent")
    result["reoptimize_selected_task_workers"] = True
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
        result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
    )
    write_csv(args.output_dir / "summary.csv", [result])
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Scheduler V7 selected-task worker reassignment",
            "train_seed_range": [SEED_START, SEED_START + SEEDS - 1],
            "control": "frozen Baseline V19 global greedy",
            "candidate": "same selected tasks, optimal compatible workers",
            "rule": (
                "Candidate needs positive paired mean, trimmed mean and median, "
                "with positive signs exceeding negative. LCB95>0 is strong."
            ),
            "result": result,
        }, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"reassign=True: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, moves="
        f"{result['candidate_move_mean']:.1f} "
        f"({result['move_delta_mean']:+.1f}), "
        f"passed={result['passed_train_filter']}"
    )


if __name__ == "__main__":
    main()
