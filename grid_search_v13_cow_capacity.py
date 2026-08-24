"""Animals V12: re-optimize MAX_COWS after V13's delayed full capacity."""

import argparse
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_late_cows import load_rows, paired_by_seed, write_csv
from grid_search_time_exponent import summarize


CAPACITIES = (8, 9, 10, 11, 12, 14)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=65000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--capacities", type=int, nargs="+", default=CAPACITIES)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/animals_v12_v13_cow_capacity_train12"),
    )
    args = parser.parse_args()
    if 10 not in args.capacities or any(value < 8 for value in args.capacities):
        raise ValueError("Grid must include V13 control 10 and capacities >= 8")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for capacity in args.capacities:
        csv_path = args.output_dir / f"max_cows_{capacity}.csv"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        if rows is None:
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v13",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=None,
                workers=args.workers,
                seed_start=args.seed_start,
                max_cows=capacity,
                early_cow_capacity=8,
                cow_full_capacity_day=15,
                cow_branch_min_day=6,
            )
            source = "executed"
        else:
            source = "reused"

        result = summarize(float(capacity), rows, 0, source=source)
        result.pop("time_exponent")
        result["max_cows"] = capacity
        results.append(result)
        if capacity == 10 and any(value != 0 for value in paired_by_seed(rows).values()):
            raise RuntimeError("MAX_COWS=10 failed exact V13 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    for row in results:
        print(
            f"cows={row['max_cows']}: mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, winrate={row['win_rate']:.2%}"
        )


if __name__ == "__main__":
    main()
