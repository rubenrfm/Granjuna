"""Economy V4 TRAIN25: disable Fertilizer application only."""
import json, time
from pathlib import Path
from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import sha256
from grid_search_late_cows import animal_diagnostics, load_rows, load_telemetry, write_csv
from grid_search_time_exponent import summarize

FROZEN_SHA = "19CE6B11B2AFABDA5191EF01B6AAE95B2AB7935B257B15B25754A94D5FE66F18"

def main():
    for path in (Path("baselines/baseline_v7.py"), Path("submission.py")):
        if sha256(path) != FROZEN_SHA: raise ValueError(f"Frozen V7 mismatch: {path}")
    out = Path("benchmarks/economy_v4_no_fertilizer_application_train25"); out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "no_fertilizer_application_23000_23024.csv"; telemetry_path = out / "no_fertilizer_application.telemetry.json"
    rows = load_rows(csv_path, 23000, 25); telemetry = load_telemetry(telemetry_path, 23000, 25)
    if rows is None or telemetry is None:
        begun = time.perf_counter(); rows = benchmark(agent_a=agent, agent_b="baseline_v7", num_seeds=25, csv_filename=csv_path, telemetry_filename=telemetry_path, workers=12, seed_start=23000, enable_fertilizer_application=False)
        elapsed = time.perf_counter() - begun; telemetry = load_telemetry(telemetry_path, 23000, 25)
    else: elapsed = 0.0
    result = summarize(0.0, rows, elapsed); result.pop("time_exponent"); result["enable_fertilizer_application"] = False; result.update(animal_diagnostics(telemetry))
    promising = result["paired_margin_mean"] > 0 and result["paired_trimmed_mean"] > 0 and result["paired_margin_median"] > 0 and result["positive_seeds"] > result["negative_seeds"]
    write_csv(out / "summary.csv", [result]); (out / "decision.json").write_text(json.dumps({"promising": promising, "strong": promising and result["lcb95"] > 0}, indent=2) + "\n", encoding="utf-8")
    print(f"Economy V4 TRAIN25: mean=${result['paired_margin_mean']:+,.2f}, trimmed=${result['paired_trimmed_mean']:+,.2f}, median=${result['paired_margin_median']:+,.2f}, LCB95=${result['lcb95']:+,.2f}, signs={result['positive_seeds']}/{result['negative_seeds']}/{result['neutral_seeds']}, promising={promising}")

if __name__ == "__main__": main()
