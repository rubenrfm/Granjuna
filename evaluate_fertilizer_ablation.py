"""Locked Economy V4 Validation/Holdout evaluator."""
import argparse, json, time
from pathlib import Path
from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import summarize

SHA = "19CE6B11B2AFABDA5191EF01B6AAE95B2AB7935B257B15B25754A94D5FE66F18"
STAGES = {"validation": (24000, 50), "holdout": (25000, 100)}
def main():
    p=argparse.ArgumentParser(); p.add_argument("stage", choices=STAGES); p.add_argument("--workers", type=int, default=12); a=p.parse_args(); start,n=STAGES[a.stage]
    if a.stage=="holdout":
        d=Path("benchmarks/economy_v4_no_fertilizer_validation/decision.json")
        if not d.is_file() or not json.loads(d.read_text()).get("passes_validation"): raise ValueError("Holdout closed")
    for f in (Path("baselines/baseline_v7.py"),Path("submission.py")):
        if sha256(f)!=SHA: raise ValueError("Frozen V7 hash mismatch")
    out=Path(f"benchmarks/economy_v4_no_fertilizer_{a.stage}"); out.mkdir(parents=True,exist_ok=True); raw=out/f"no_fertilizer_{start}_{start+n-1}.csv"; rows=load_rows(raw)
    if rows is None:
        t=time.perf_counter(); rows=benchmark(agent_a=agent,agent_b="baseline_v7",num_seeds=n,csv_filename=raw,workers=a.workers,seed_start=start,enable_fertilizer_application=False,telemetry_filename=None); elapsed=time.perf_counter()-t
    else: elapsed=0
    verify_slice(rows,start,n,a.stage); r=summarize(0,rows,elapsed); r.pop("time_exponent"); r["enable_fertilizer_application"]=False
    c={"lcb":r["lcb95"]>0,"mean":r["paired_margin_mean"]>0,"trimmed":r["paired_trimmed_mean"]>0,"median":r["paired_margin_median"]>0,"signs":r["positive_seeds"]>r["negative_seeds"],"winrate":r["win_rate"]>.5}; passes=all(c.values())
    write_csv(out/"summary.csv",[r]); (out/"decision.json").write_text(json.dumps({f"passes_{a.stage}":passes,"criteria":c},indent=2)+"\n")
    print(f"Economy V4 {a.stage}: mean=${r['paired_margin_mean']:+,.2f}, trimmed=${r['paired_trimmed_mean']:+,.2f}, median=${r['paired_margin_median']:+,.2f}, LCB95=${r['lcb95']:+,.2f}, signs={r['positive_seeds']}/{r['negative_seeds']}/{r['neutral_seeds']}, winrate={r['win_rate']:.2%}, passes={passes}")
if __name__=="__main__": main()
