"""Animals V6 TRAIN25 confirmation for Cow capacities 7 and 8."""
import argparse, json, math, time
from pathlib import Path
from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import load_rows, sha256, strong, verify_slice
from grid_search_early_hire_floor import write_csv
from grid_search_time_exponent import direct_comparison, summarize

TARGETS=(7,8)
HASHES={7:"F74E623AE5EDE16B626F73C56A26386CF044DEE9779915DFD250AF70601D3C33",8:"7BC75F22C0D691FD4715E6291FF3D23AEBC232261B74C682DBF2F962A1BBC2DB"}
EXPECTED={7:(1525.625,1450.3,996.5,99.74671607445589,9,3,0),8:(438.75,267.4,319.0,-845.2465771891036,7,5,0)}
FIELDS=("paired_margin_mean","paired_trimmed_mean","paired_margin_median","lcb95","positive_seeds","negative_seeds","neutral_seeds")

def main():
    p=argparse.ArgumentParser(); p.add_argument("--workers",type=int,default=12); p.add_argument("--reuse-dir",type=Path,default=Path("benchmarks/animals_v6_v7_cow_capacity_train12")); p.add_argument("--output-dir",type=Path,default=Path("benchmarks/animals_v6_v7_cow_capacity_train25")); a=p.parse_args(); a.output_dir.mkdir(parents=True,exist_ok=True)
    full={}; results={}
    for target in TARGETS:
        old_path=a.reuse_dir/f"max_cows_{target}.csv"; old=load_rows(old_path)
        if old is None or sha256(old_path)!=HASHES[target]: raise ValueError(f"Invalid locked TRAIN12 for {target}")
        verify_slice(old,29000,12,f"cows={target} TRAIN12"); check=summarize(float(target),old,0)
        for field,expected in zip(FIELDS,EXPECTED[target]):
            actual=check[field]
            if isinstance(expected,float) and not math.isclose(actual,expected,rel_tol=0,abs_tol=1e-9): raise ValueError(f"{target} {field} mismatch")
            if not isinstance(expected,float) and actual!=expected: raise ValueError(f"{target} {field} mismatch")
        new_path=a.output_dir/f"max_cows_{target}_seeds_29012_29024.csv"; new=load_rows(new_path)
        if new is None:
            begun=time.perf_counter(); new=benchmark(agent_a=agent,agent_b="baseline_v7",num_seeds=13,csv_filename=new_path,workers=a.workers,seed_start=29012,max_cows=target,max_sheep=0,cow_branch_min_day=8,telemetry_filename=None); elapsed=time.perf_counter()-begun
        else: elapsed=0
        verify_slice(new,29012,13,f"cows={target} extension"); full[target]=sorted(old+new,key=lambda r:(r["seed"],r["seat_a"])); verify_slice(full[target],29000,25,f"cows={target} TRAIN25"); write_csv(a.output_dir/f"max_cows_{target}_train25.csv",full[target])
        r=summarize(float(target),full[target],elapsed); r.pop("time_exponent"); r["max_cows"]=target; results[target]=r
    detail,direct=direct_comparison(7.0,full[7],8.0,full[8]); s7,s8=strong(results[7]),strong(results[8])
    if s7 and s8 and direct["ci95_low"]>0: selected,reason=7,"direct_ci_favors_7"
    elif s7 and s8 and direct["ci95_high"]<0: selected,reason=8,"direct_ci_favors_8"
    elif s7 and not s8: selected,reason=7,"only_7_strong"
    elif s8 and not s7: selected,reason=8,"only_8_strong"
    elif s7 and s8: selected,reason=7,"preregistered_min_capacity_tiebreak"
    else: selected,reason=None,"no_strong_candidate"
    write_csv(a.output_dir/"ranking.csv",sorted(results.values(),key=lambda r:r["paired_margin_mean"],reverse=True)); write_csv(a.output_dir/"direct_comparison_by_seed.csv",detail); write_csv(a.output_dir/"direct_comparison_summary.csv",[direct]); (a.output_dir/"selection.json").write_text(json.dumps({"selected_max_cows":selected,"reason":reason,**direct},indent=2)+"\n")
    for t,r in results.items(): print(f"cows={t}: mean=${r['paired_margin_mean']:+,.2f}, trimmed=${r['paired_trimmed_mean']:+,.2f}, median=${r['paired_margin_median']:+,.2f}, LCB95=${r['lcb95']:+,.2f}, signs={r['positive_seeds']}/{r['negative_seeds']}/{r['neutral_seeds']}")
    print(f"D=PM(7)-PM(8): mean=${direct['mean_difference']:+,.2f}, CI95=[${direct['ci95_low']:+,.2f},${direct['ci95_high']:+,.2f}], 7/ties/8={direct['left_wins']}/{direct['ties']}/{direct['right_wins']}; selected={selected} ({reason})")
if __name__=="__main__": main()
