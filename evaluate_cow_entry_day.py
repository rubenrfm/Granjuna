"""Locked Animals V3 Validation/Holdout evaluator for Cow entry day 8."""
import argparse, json, time
from pathlib import Path
from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize

DAY = 8
FROZEN_SHA = "536B02E29EBD03EFBA7C2EB43E7050441D43611A475EDE7BD6530A907FF09132"
STAGES = {"validation": (18000, 50), "holdout": (19000, 100)}

def main():
    p = argparse.ArgumentParser(); p.add_argument("stage", choices=STAGES); p.add_argument("--workers", type=int, default=12); args = p.parse_args()
    start, seeds = STAGES[args.stage]
    if args.stage == "holdout":
        d = Path("benchmarks/animals_v3_cow_day8_validation/decision.json")
        if not d.is_file() or not json.loads(d.read_text(encoding="utf-8")).get("passes_validation"):
            raise ValueError("Holdout closed: Validation has not passed")
    for frozen in (Path("baselines/baseline_v6.py"), Path("submission.py")):
        if sha256(frozen) != FROZEN_SHA: raise ValueError(f"Frozen V6 hash mismatch: {frozen}")
    out = Path(f"benchmarks/animals_v3_cow_day8_{args.stage}"); out.mkdir(parents=True, exist_ok=True)
    raw_path = out / f"cow_day_8_{args.stage}_{start}_{start + seeds - 1}.csv"
    rows = load_rows(raw_path)
    if rows is None:
        begun = time.perf_counter()
        rows = benchmark(agent_a=agent, agent_b="baseline_v6", num_seeds=seeds, csv_filename=raw_path, workers=args.workers, seed_start=start, max_cows=5, cow_branch_min_day=DAY, telemetry_filename=None)
        elapsed, source = time.perf_counter() - begun, "executed"
    else: elapsed, source = 0.0, "reused"
    verify_slice(rows, start, seeds, args.stage)
    result = summarize(float(DAY), rows, elapsed, source=source); result.pop("time_exponent"); result["cow_branch_min_day"] = DAY
    criteria = {"lcb95_positive": result["lcb95"] > 0, "paired_mean_positive": result["paired_margin_mean"] > 0, "trimmed_mean_positive": result["paired_trimmed_mean"] > 0, "paired_median_positive": result["paired_margin_median"] > 0, "positive_seeds_majority": result["positive_seeds"] > result["negative_seeds"], "win_rate_above_50_percent": result["win_rate"] > .5}
    passes = all(criteria.values()); write_csv(out / "summary.csv", [result])
    (out / "decision.json").write_text(json.dumps({f"passes_{args.stage}": passes, "criteria": criteria}, indent=2) + "\n", encoding="utf-8")
    print(f"Animals V3 {args.stage}: mean=${result['paired_margin_mean']:+,.2f}, trimmed=${result['paired_trimmed_mean']:+,.2f}, median=${result['paired_margin_median']:+,.2f}, LCB95=${result['lcb95']:+,.2f}, signs={result['positive_seeds']}/{result['negative_seeds']}/{result['neutral_seeds']}, winrate={result['win_rate']:.2%}, passes={passes}")

if __name__ == "__main__": main()
