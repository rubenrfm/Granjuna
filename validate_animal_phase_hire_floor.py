"""Workers V3 Validation for the single pre-selected late hire floor 5."""

from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_late_cows import load_rows, write_csv
from grid_search_time_exponent import summarize


SEED_START = 36000
SEEDS = 50
FLOOR = 5
OUTPUT_DIR = Path("benchmarks/workers_v3_animal_phase_hire_floor_validation")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = OUTPUT_DIR / "floor_5.csv"
    rows = load_rows(csv_path, SEED_START, SEEDS)
    source = "reused"
    if rows is None:
        rows = benchmark(
            agent_a=agent,
            agent_b="baseline_v8",
            num_seeds=SEEDS,
            csv_filename=csv_path,
            workers=12,
            seed_start=SEED_START,
            animal_phase_hire_floor=FLOOR,
        )
        source = "executed"

    result = summarize(float(FLOOR), rows, 0, source=source)
    result.pop("time_exponent")
    result["animal_phase_hire_floor"] = FLOOR
    write_csv(OUTPUT_DIR / "summary.csv", [result])
    passes = (
        result["lcb95"] > 0
        and result["paired_margin_mean"] > 0
        and result["paired_trimmed_mean"] > 0
        and result["paired_margin_median"] > 0
        and result["positive_seeds"] > result["negative_seeds"]
        and result["win_rate"] > 0.5
    )
    print(
        f"floor={FLOOR}: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, winrate={result['win_rate']:.2%}, "
        f"PASS={passes}"
    )


if __name__ == "__main__":
    main()
