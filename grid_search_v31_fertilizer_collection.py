"""Animals V28: causally ablate Cow Fertilizer collection under frozen V31."""

import argparse
import json
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from confirm_late_cows_train25 import sha256
from grid_search_late_cows import (
    animal_diagnostics,
    load_rows,
    load_telemetry,
    paired_by_seed,
    write_csv,
)
from grid_search_time_exponent import summarize


BASELINE_V31_SHA256 = (
    "4DC04D9B6C8CB6E027ADEA228B7BCE8547E15C871B64E76A7D85F9DDA2A5863A"
)
VARIANTS = (True, False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=224000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/animals_v28_v31_fertilizer_collection_train12"),
    )
    args = parser.parse_args()
    if sha256(Path("baselines/baseline_v31.py")) != BASELINE_V31_SHA256:
        raise RuntimeError("Frozen Baseline V31 hash mismatch")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for enabled in VARIANTS:
        label = "enabled_control" if enabled else "disabled_candidate"
        csv_path = args.output_dir / f"{label}.csv"
        telemetry_path = args.output_dir / f"{label}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            started = time.perf_counter()
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v31",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=telemetry_path,
                workers=args.workers,
                seed_start=args.seed_start,
                enable_fertilizer_collection=enabled,
            )
            elapsed = time.perf_counter() - started
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(float(enabled), rows, elapsed, source=source)
        result.pop("time_exponent")
        result["enable_fertilizer_collection"] = enabled
        result.update(animal_diagnostics(telemetry))
        result["passed_train_filter"] = (
            not enabled
            and result["paired_margin_mean"] > 0
            and result["paired_trimmed_mean"] > 0
            and result["paired_margin_median"] > 0
            and result["positive_seeds"] > result["negative_seeds"]
        )
        results.append(result)
        if enabled and any(paired_by_seed(rows).values()):
            raise RuntimeError("Enabled control failed exact V31 reproduction")

    results.sort(key=lambda row: (
        row["paired_margin_mean"], row["paired_trimmed_mean"],
        row["paired_margin_median"], row["lcb95"], row["positive_seeds"],
    ), reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    (args.output_dir / "selection.json").write_text(
        json.dumps({
            "family": "Animals V28 V31 Fertilizer collection ablation",
            "train_seed_range": [args.seed_start, args.seed_start + args.seeds - 1],
            "control": True,
            "candidate": False,
            "rule": (
                "Disabled advances only with positive paired mean, trimmed mean "
                "and median and positive signs exceeding negative. LCB95>0 is "
                "strong. The enabled control must exactly reproduce V31."
            ),
            "ranking": results,
        }, indent=2) + "\n", encoding="utf-8",
    )
    for row in results:
        print(
            f"collection={row['enable_fertilizer_collection']}: "
            f"mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, "
            f"median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs="
            f"{row['positive_seeds']}/{row['negative_seeds']}/"
            f"{row['neutral_seeds']}, fertilizer="
            f"{row['fertilizer_harvested_mean']:.1f}/"
            f"${row['fertilizer_revenue_mean']:,.0f}, actions="
            f"{row['fertilizer_actions_mean']:.1f}, "
            f"MOVE={row['move_actions_mean']:.1f}, "
            f"Milk=${row['milk_revenue_mean']:,.0f}, "
            f"passed={row['passed_train_filter']}"
        )


if __name__ == "__main__":
    main()
