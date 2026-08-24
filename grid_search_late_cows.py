"""Animals V2: late Cow capacity grid on virgin TRAIN12 seeds."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark
from grid_search_time_exponent import summarize


TARGETS = (0, 1, 2, 3, 4)


def mean(values):
    return statistics.fmean(values) if values else 0.0


def load_rows(path, seed_start, seeds):
    if not path.is_file():
        return None
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    expected = {(seed, seat) for seed in range(seed_start, seed_start + seeds) for seat in (0, 1)}
    try:
        actual = {(int(row["seed"]), int(row["seat_a"])) for row in rows}
    except (KeyError, TypeError, ValueError):
        return None
    if actual != expected or len(rows) != seeds * 2:
        return None
    for row in rows:
        row["seed"] = int(row["seed"])
        row["seat_a"] = int(row["seat_a"])
        row["margin"] = float(row["margin"])
        row["reward_a"] = float(row["reward_a"])
        row["reward_b"] = float(row["reward_b"])
    return rows


def load_telemetry(path, seed_start, seeds):
    if not path.is_file():
        return None
    records = json.loads(path.read_text(encoding="utf-8"))
    expected = {(seed, seat) for seed in range(seed_start, seed_start + seeds) for seat in (0, 1)}
    actual = {(int(row["seed"]), int(row["seat_a"])) for row in records}
    if actual != expected or len(records) != seeds * 2:
        return None
    return records


def animal_diagnostics(records):
    per_game = []
    for record in records:
        candidate_days = [(int(day["day"]), day["a"]) for day in record["days"]]
        final = candidate_days[-1][1]
        first_purchase_days = [
            day
            for day, snapshot in candidate_days
            if snapshot.get("cumulative_animals_bought_by_species", {}).get("COW", 0) > 0
        ]
        first_live_days = [
            day for day, snapshot in candidate_days if snapshot.get("n_cow", 0) > 0
        ]
        actions = final.get("cumulative_actions_issued_by_type", {})
        bought = float(
            final.get("cumulative_animals_bought_by_species", {}).get("COW", 0)
        )
        max_live = max(float(snapshot.get("n_cow", 0)) for _, snapshot in candidate_days)
        per_game.append(
            {
                "cow_bought": bought,
                "cow_spend": float(
                    final.get("cumulative_animal_spend_by_species", {}).get("COW", 0)
                ),
                "max_live_cows": max_live,
                "replacement_proxy": max(0.0, bought - max_live),
                "first_purchase_day": min(first_purchase_days) if first_purchase_days else None,
                "first_live_day": min(first_live_days) if first_live_days else None,
                "milk_harvested": float(
                    final.get("cumulative_harvested_by_product", {}).get("MILK", 0)
                ),
                "fertilizer_harvested": float(
                    final.get("cumulative_harvested_by_product", {}).get("FERTILIZER", 0)
                ),
                "milk_revenue": float(
                    final.get("cumulative_revenue_by_product", {}).get("MILK", 0)
                ),
                "fertilizer_revenue": float(
                    final.get("cumulative_revenue_by_product", {}).get("FERTILIZER", 0)
                ),
                "wheat_product_spend": float(
                    final.get("cumulative_product_spend_by_item", {}).get("WHEAT", 0)
                ),
                "feed_actions": float(actions.get("FEED", 0)),
                "care_actions": float(actions.get("CARE", 0)),
                "fertilizer_actions": float(actions.get("COLLECT_FERTILIZER", 0)),
                "harvest_actions": float(actions.get("HARVEST", 0)),
                "move_actions": float(actions.get("MOVE", 0)),
                "peak_productive_tiles": max(
                    float(snapshot.get("productive_tiles", 0))
                    for _, snapshot in candidate_days
                ),
                "final_money": float(final.get("money", 0)),
                "max_money_replay_error": float(record.get("max_money_replay_error", 0)),
            }
        )
    return {
        "cow_bought_mean": mean([row["cow_bought"] for row in per_game]),
        "cow_spend_mean": mean([row["cow_spend"] for row in per_game]),
        "max_live_cows_mean": mean([row["max_live_cows"] for row in per_game]),
        "replacement_proxy_mean": mean([row["replacement_proxy"] for row in per_game]),
        "purchase_rate": mean([row["cow_bought"] > 0 for row in per_game]),
        "first_purchase_day_mean": mean(
            [row["first_purchase_day"] for row in per_game if row["first_purchase_day"] is not None]
        ),
        "first_live_day_mean": mean(
            [row["first_live_day"] for row in per_game if row["first_live_day"] is not None]
        ),
        "milk_harvested_mean": mean([row["milk_harvested"] for row in per_game]),
        "fertilizer_harvested_mean": mean([row["fertilizer_harvested"] for row in per_game]),
        "milk_revenue_mean": mean([row["milk_revenue"] for row in per_game]),
        "fertilizer_revenue_mean": mean([row["fertilizer_revenue"] for row in per_game]),
        "wheat_product_spend_mean": mean([row["wheat_product_spend"] for row in per_game]),
        "feed_actions_mean": mean([row["feed_actions"] for row in per_game]),
        "care_actions_mean": mean([row["care_actions"] for row in per_game]),
        "fertilizer_actions_mean": mean([row["fertilizer_actions"] for row in per_game]),
        "harvest_actions_mean": mean([row["harvest_actions"] for row in per_game]),
        "move_actions_mean": mean([row["move_actions"] for row in per_game]),
        "peak_productive_tiles_mean": mean([row["peak_productive_tiles"] for row in per_game]),
        "final_money_mean": mean([row["final_money"] for row in per_game]),
        "max_money_replay_error": max(row["max_money_replay_error"] for row in per_game),
    }


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def paired_by_seed(rows):
    grouped = {}
    for row in rows:
        grouped.setdefault(int(row["seed"]), []).append(float(row["margin"]))
    return {
        seed: mean(seed_margins)
        for seed, seed_margins in sorted(grouped.items())
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=11000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--targets", type=int, nargs="+", default=TARGETS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/animals_v2_late_cows_train12"),
    )
    args = parser.parse_args()
    if 0 not in args.targets or any(target < 0 for target in args.targets):
        raise ValueError("The grid must include the exact control 0 and no negatives")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for target in args.targets:
        csv_path = args.output_dir / f"max_cows_{target}.csv"
        telemetry_path = args.output_dir / f"max_cows_{target}.telemetry.json"
        rows = load_rows(csv_path, args.seed_start, args.seeds)
        telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
        if rows is None or telemetry is None:
            started = time.perf_counter()
            rows = benchmark(
                agent_a=agent,
                agent_b="baseline_v5",
                num_seeds=args.seeds,
                csv_filename=csv_path,
                telemetry_filename=telemetry_path,
                workers=args.workers,
                seed_start=args.seed_start,
                max_cows=target,
            )
            elapsed = time.perf_counter() - started
            telemetry = load_telemetry(telemetry_path, args.seed_start, args.seeds)
            source = "executed"
        else:
            elapsed = 0.0
            source = "reused"

        result = summarize(float(target), rows, elapsed, source=source)
        result["max_cows"] = target
        result.pop("time_exponent")
        result.update(animal_diagnostics(telemetry))
        results.append(result)

        if target == 0 and any(
            margin != 0 for margin in paired_by_seed(rows).values()
        ):
            raise RuntimeError(
                "MAX_COWS=0 failed exact paired V5 reproduction; aborting grid"
            )

    results.sort(key=lambda row: row["paired_margin_mean"], reverse=True)
    write_csv(args.output_dir / "ranking.csv", results)

    print("\nANIMALS V2 — LATE COW CAPACITY TRAIN12")
    print(
        f"{'rank':>4} {'cows':>4} {'mean':>12} {'trimmed':>12} {'median':>12} "
        f"{'LCB95':>12} {'+/-/=':>9} {'bought/live':>13} {'milk$':>10} "
        f"{'fert':>7} {'wheat$':>9} {'repl':>7}"
    )
    for rank, row in enumerate(results, 1):
        signs = f"{row['positive_seeds']}/{row['negative_seeds']}/{row['neutral_seeds']}"
        bought_live = f"{row['cow_bought_mean']:.2f}/{row['max_live_cows_mean']:.2f}"
        print(
            f"{rank:>4} {row['max_cows']:>4} "
            f"${row['paired_margin_mean']:>+11,.2f} "
            f"${row['paired_trimmed_mean']:>+11,.2f} "
            f"${row['paired_margin_median']:>+11,.2f} "
            f"${row['lcb95']:>+11,.2f} {signs:>9} {bought_live:>13} "
            f"${row['milk_revenue_mean']:>9,.2f} "
            f"{row['fertilizer_harvested_mean']:>7.2f} "
            f"${row['wheat_product_spend_mean']:>8,.2f} "
            f"{row['replacement_proxy_mean']:>7.2f}"
        )


if __name__ == "__main__":
    main()
