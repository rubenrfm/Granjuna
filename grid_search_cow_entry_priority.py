"""Animals V4: discrete Cow entry-priority tiers on virgin TRAIN12."""
import argparse
from pathlib import Path
from agent import agent
from benchmark import benchmark
from grid_search_late_cows import animal_diagnostics, load_rows, load_telemetry, paired_by_seed, write_csv
from grid_search_time_exponent import summarize

PRIORITIES = (800, 900, 1050, 1150, 1250)

def main():
    p = argparse.ArgumentParser(); p.add_argument("--seeds", type=int, default=12); p.add_argument("--seed-start", type=int, default=20000); p.add_argument("--workers", type=int, default=12); p.add_argument("--priorities", type=int, nargs="+", default=PRIORITIES); p.add_argument("--output-dir", type=Path, default=Path("benchmarks/animals_v4_cow_entry_priority_train12")); args = p.parse_args()
    if 1050 not in args.priorities: raise ValueError("Grid must include exact V7 control 1050")
    args.output_dir.mkdir(parents=True, exist_ok=True); results = []
    for priority in args.priorities:
        csv_path = args.output_dir / f"priority_{priority}.csv"; telemetry_path = args.output_dir / f"priority_{priority}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds); telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            rows = benchmark(agent_a=agent, agent_b="baseline_v7", num_seeds=args.seeds, csv_filename=csv_path, telemetry_filename=telemetry_path, workers=args.workers, seed_start=args.seed_start, max_cows=5, cow_branch_min_day=8, cow_entry_priority=priority)
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds); source = "executed"
        else: source = "reused"
        row = summarize(float(priority), rows, 0.0, source=source); row.pop("time_exponent"); row["cow_entry_priority"] = priority; row.update(animal_diagnostics(telemetry)); results.append(row)
        if priority == 1050 and any(value != 0 for value in paired_by_seed(rows).values()): raise RuntimeError("Priority-1050 control failed V7 reproduction")
    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True); write_csv(args.output_dir / "ranking.csv", results)
    for row in results: print(f"priority={row['cow_entry_priority']}: mean=${row['paired_margin_mean']:+,.2f}, trimmed=${row['paired_trimmed_mean']:+,.2f}, median=${row['paired_margin_median']:+,.2f}, LCB95=${row['lcb95']:+,.2f}, signs={row['positive_seeds']}/{row['negative_seeds']}/{row['neutral_seeds']}, first-live={row['first_live_day_mean']:.2f}, milk=${row['milk_revenue_mean']:,.2f}, wheat=${row['wheat_product_spend_mean']:,.2f}")

if __name__ == "__main__": main()
