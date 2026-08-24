"""Animals V6: re-optimize Cow capacity after V7's day-8 infrastructure."""
import argparse
from pathlib import Path
from agent import agent
from benchmark import benchmark
from grid_search_late_cows import animal_diagnostics, load_rows, load_telemetry, paired_by_seed, write_csv
from grid_search_time_exponent import summarize

TARGETS = (3, 4, 5, 6, 7, 8)
def main():
    p=argparse.ArgumentParser(); p.add_argument("--seeds",type=int,default=12); p.add_argument("--seed-start",type=int,default=29000); p.add_argument("--workers",type=int,default=12); p.add_argument("--targets",type=int,nargs="+",default=TARGETS); p.add_argument("--output-dir",type=Path,default=Path("benchmarks/animals_v6_v7_cow_capacity_train12")); a=p.parse_args()
    if 5 not in a.targets: raise ValueError("Grid must include exact V7 control capacity 5")
    a.output_dir.mkdir(parents=True,exist_ok=True); results=[]
    for target in a.targets:
        csv_path=a.output_dir/f"max_cows_{target}.csv"; telemetry_path=a.output_dir/f"max_cows_{target}.telemetry.json"; rows=load_rows(csv_path,a.seed_start,a.seeds); telemetry=load_telemetry(telemetry_path,a.seed_start,a.seeds)
        if rows is None or telemetry is None:
            rows=benchmark(agent_a=agent,agent_b="baseline_v7",num_seeds=a.seeds,csv_filename=csv_path,telemetry_filename=telemetry_path,workers=a.workers,seed_start=a.seed_start,max_cows=target,max_sheep=0,cow_branch_min_day=8)
            telemetry=load_telemetry(telemetry_path,a.seed_start,a.seeds); source="executed"
        else: source="reused"
        r=summarize(float(target),rows,0,source=source); r.pop("time_exponent"); r["max_cows"]=target; r.update(animal_diagnostics(telemetry)); results.append(r)
        if target==5 and any(v!=0 for v in paired_by_seed(rows).values()): raise RuntimeError("MAX_COWS=5 failed exact V7 reproduction")
    results.sort(key=lambda r:r["paired_margin_mean"],reverse=True); write_csv(a.output_dir/"ranking.csv",results)
    for r in results: print(f"cows={r['max_cows']}: mean=${r['paired_margin_mean']:+,.2f}, trimmed=${r['paired_trimmed_mean']:+,.2f}, median=${r['paired_margin_median']:+,.2f}, LCB95=${r['lcb95']:+,.2f}, signs={r['positive_seeds']}/{r['negative_seeds']}/{r['neutral_seeds']}, bought/live={r['cow_bought_mean']:.2f}/{r['max_live_cows_mean']:.2f}, milk=${r['milk_revenue_mean']:,.2f}, wheat=${r['wheat_product_spend_mean']:,.2f}")
if __name__=="__main__": main()
