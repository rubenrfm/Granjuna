"""Land V4 Validation for the selected no-first-expansion policy."""

from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_late_cows import load_rows, write_csv
from grid_search_time_exponent import summarize


SEED_START = 45000
SEEDS = 50
THRESHOLD = 26
OUTPUT_DIR = Path("benchmarks/land_v4_no_first_expansion_validation")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / "threshold_26.csv"
    rows = load_rows(path, SEED_START, SEEDS)
    source = "reused"
    if rows is None:
        rows = benchmark(
            agent_a=agent,
            agent_b="baseline_v9",
            num_seeds=SEEDS,
            csv_filename=path,
            workers=12,
            seed_start=SEED_START,
            first_expansion_min_productive_tiles=THRESHOLD,
        )
        source = "executed"
    result = summarize(2.10, rows, 0, source=source)
    result.pop("time_exponent")
    result["first_expansion_min_productive_tiles"] = THRESHOLD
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
        f"T={THRESHOLD}: mean=${result['paired_margin_mean']:+,.2f}, "
        f"trimmed=${result['paired_trimmed_mean']:+,.2f}, "
        f"median=${result['paired_margin_median']:+,.2f}, "
        f"LCB95=${result['lcb95']:+,.2f}, signs="
        f"{result['positive_seeds']}/{result['negative_seeds']}/"
        f"{result['neutral_seeds']}, winrate={result['win_rate']:.2%}, "
        f"PASS={passes}"
    )


if __name__ == "__main__":
    main()
