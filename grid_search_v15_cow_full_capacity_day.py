"""Animals V15: tune when V15 expands from eight to thirteen Cows."""

import argparse
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_late_cows import load_rows, paired_by_seed, write_csv
from grid_search_time_exponent import summarize


FULL_CAPACITY_DAYS = (12, 15, 18, 21, 24)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=80000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--days", type=int, nargs="+", default=FULL_CAPACITY_DAYS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/animals_v15_v15_cow_full_day_train12"),
    )
    args = parser.parse_args()
    if 15 not in args.days or any(day < 6 for day in args.days):
        raise ValueError("Grid must include exact V15 control day 15 and days >= 6")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for day in args.days:
        csv_path = args.output_dir / f"full_capacity_day_{day}.csv"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        if rows is None:
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v15",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=None,
                workers=args.workers,
                seed_start=args.seed_start,
                cow_full_capacity_day=day,
            )
            source = "executed"
        else:
            source = "reused"

        result = summarize(float(day), rows, 0, source=source)
        result.pop("time_exponent")
        result["cow_full_capacity_day"] = day
        results.append(result)
        if day == 15 and any(value != 0 for value in paired_by_seed(rows).values()):
            raise RuntimeError("Full-capacity day 15 failed exact V15 reproduction")

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    for row in results:
        print(
            f"day={row['cow_full_capacity_day']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, winrate={row['win_rate']:.2%}"
        )


if __name__ == "__main__":
    main()
