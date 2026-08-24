"""Animals V5: incremental Sheep capacity on virgin TRAIN12."""

import argparse
import statistics
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_late_cows import (
    load_rows,
    load_telemetry,
    paired_by_seed,
    write_csv,
)
from grid_search_time_exponent import summarize


TARGETS = (0, 1, 2, 3, 4)


def mean(values):
    return statistics.fmean(values) if values else 0.0


def sheep_diagnostics(records):
    games = []
    for record in records:
        days = [(int(row["day"]), row["a"]) for row in record["days"]]
        final = days[-1][1]
        bought = float(final.get("cumulative_animals_bought_by_species", {}).get("SHEEP", 0))
        live = [float(snapshot.get("n_sheep", 0)) for _, snapshot in days]
        first_purchase = [day for day, snapshot in days if snapshot.get("cumulative_animals_bought_by_species", {}).get("SHEEP", 0) > 0]
        first_live = [day for day, snapshot in days if snapshot.get("n_sheep", 0) > 0]
        actions = final.get("cumulative_actions_issued_by_type", {})
        games.append({
            "sheep_bought": bought,
            "max_live_sheep": max(live),
            "replacement_proxy": max(0.0, bought - max(live)),
            "first_purchase_day": min(first_purchase) if first_purchase else None,
            "first_live_day": min(first_live) if first_live else None,
            "wool_harvested": float(final.get("cumulative_harvested_by_product", {}).get("WOOL", 0)),
            "wool_revenue": float(final.get("cumulative_revenue_by_product", {}).get("WOOL", 0)),
            "fertilizer_harvested": float(final.get("cumulative_harvested_by_product", {}).get("FERTILIZER", 0)),
            "fertilizer_revenue": float(final.get("cumulative_revenue_by_product", {}).get("FERTILIZER", 0)),
            "wheat_spend": float(final.get("cumulative_product_spend_by_item", {}).get("WHEAT", 0)),
            "feed_actions": float(actions.get("FEED", 0)),
            "care_actions": float(actions.get("CARE", 0)),
            "move_actions": float(actions.get("MOVE", 0)),
        })
    return {
        "sheep_bought_mean": mean([g["sheep_bought"] for g in games]),
        "max_live_sheep_mean": mean([g["max_live_sheep"] for g in games]),
        "replacement_proxy_mean": mean([g["replacement_proxy"] for g in games]),
        "first_purchase_day_mean": mean([g["first_purchase_day"] for g in games if g["first_purchase_day"] is not None]),
        "first_live_day_mean": mean([g["first_live_day"] for g in games if g["first_live_day"] is not None]),
        "wool_harvested_mean": mean([g["wool_harvested"] for g in games]),
        "wool_revenue_mean": mean([g["wool_revenue"] for g in games]),
        "fertilizer_harvested_mean": mean([g["fertilizer_harvested"] for g in games]),
        "fertilizer_revenue_mean": mean([g["fertilizer_revenue"] for g in games]),
        "wheat_product_spend_mean": mean([g["wheat_spend"] for g in games]),
        "feed_actions_mean": mean([g["feed_actions"] for g in games]),
        "care_actions_mean": mean([g["care_actions"] for g in games]),
        "move_actions_mean": mean([g["move_actions"] for g in games]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=26000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--targets", type=int, nargs="+", default=TARGETS)
    parser.add_argument("--output-dir", type=Path, default=Path("benchmarks/animals_v5_late_sheep_train12"))
    args = parser.parse_args()
    if 0 not in args.targets or any(target < 0 for target in args.targets):
        raise ValueError("Grid must include exact control zero and no negatives")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for target in args.targets:
        csv_path = args.output_dir / f"max_sheep_{target}.csv"
        telemetry_path = args.output_dir / f"max_sheep_{target}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            rows = benchmark(
                agent_a=agent, agent_b="baseline_v7", num_seeds=args.seeds,
                csv_filename=csv_path, telemetry_filename=telemetry_path,
                workers=args.workers, seed_start=args.seed_start, max_sheep=target,
            )
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            source = "reused"
        result = summarize(float(target), rows, 0.0, source=source)
        result.pop("time_exponent")
        result["max_sheep"] = target
        result.update(sheep_diagnostics(telemetry))
        results.append(result)
        if target == 0 and any(value != 0 for value in paired_by_seed(rows).values()):
            raise RuntimeError("MAX_SHEEP=0 failed exact V7 reproduction")
    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)
    print("\nANIMALS V5 — INCREMENTAL SHEEP TRAIN12")
    for row in results:
        print(
            f"sheep={row['max_sheep']}: mean=${row['paired_margin_mean']:+,.2f}, "
            f"trimmed=${row['paired_trimmed_mean']:+,.2f}, median=${row['paired_margin_median']:+,.2f}, "
            f"LCB95=${row['lcb95']:+,.2f}, signs={row['positive_seeds']}/{row['negative_seeds']}/{row['neutral_seeds']}, "
            f"bought/live={row['sheep_bought_mean']:.2f}/{row['max_live_sheep_mean']:.2f}, "
            f"first={row['first_purchase_day_mean']:.1f}/{row['first_live_day_mean']:.1f}, "
            f"wool=${row['wool_revenue_mean']:,.2f}, wheat=${row['wheat_product_spend_mean']:,.2f}"
        )


if __name__ == "__main__":
    main()
