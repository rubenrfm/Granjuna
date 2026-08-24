"""Diagnose good/bad Cow-day-6 TRAIN seeds using already-open telemetry."""

import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path


ROOT = Path("benchmarks/animals_v9_day6_failure_diagnostic")
PRICE_TELEMETRY = Path("benchmarks/animals_v9_day6_price_diagnostic.telemetry.json")
DAYS = (5, 6, 7, 8, 10, 15, 20, 29)


def mean(values):
    return statistics.fmean(values) if values else 0.0


def metrics(snapshot):
    revenue = snapshot.get("cumulative_revenue_by_product", {})
    spend = snapshot.get("cumulative_product_spend_by_item", {})
    return {
        "money": float(snapshot.get("money", 0)),
        "cows": float(snapshot.get("n_cow", 0)),
        "productive": float(snapshot.get("productive_tiles", 0)),
        "wheat_spend": float(spend.get("WHEAT", 0)),
        "milk_revenue": float(revenue.get("MILK", 0)),
        "fert_revenue": float(revenue.get("FERTILIZER", 0)),
        "melon_revenue": float(revenue.get("MELON", 0)),
        "wheat_revenue": float(revenue.get("WHEAT", 0)),
        "melon_planted": float(snapshot.get("cumulative_planted_melon", 0)),
        "wheat_planted": float(snapshot.get("cumulative_planted_wheat", 0)),
        "seed_spend": float(snapshot.get("cumulative_seed_spend", 0)),
    }


def main():
    with (ROOT / "cow_day_6.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    margins = defaultdict(list)
    for row in rows:
        margins[int(row["seed"])].append(float(row["margin"]))
    paired = {seed: mean(values) for seed, values in margins.items()}
    groups = {
        "good": {seed for seed, value in paired.items() if value > 0},
        "bad": {seed for seed, value in paired.items() if value < 0},
    }

    records = json.loads((ROOT / "cow_day_6.telemetry.json").read_text(encoding="utf-8"))
    for group, seeds in groups.items():
        print(f"\n{group.upper()} seeds={len(seeds)} {sorted(seeds)}")
        print("day   d_cash  d_cows d_prod d_milk$ d_fert$ d_melon$ d_wheat$ d_seed$ d_wheatbuy")
        selected = [record for record in records if int(record["seed"]) in seeds]
        for day in DAYS:
            deltas = []
            for record in selected:
                daily = next(item for item in record["days"] if int(item["day"]) == day)
                a = metrics(daily["a"])
                b = metrics(daily["b"])
                deltas.append({key: a[key] - b[key] for key in a})
            avg = {key: mean([row[key] for row in deltas]) for key in deltas[0]}
            print(
                f"{day:>3} {avg['money']:>+8.0f} {avg['cows']:>+7.2f} "
                f"{avg['productive']:>+6.2f} {avg['milk_revenue']:>+7.0f} "
                f"{avg['fert_revenue']:>+7.0f} {avg['melon_revenue']:>+8.0f} "
                f"{avg['wheat_revenue']:>+8.0f} {avg['seed_spend']:>+7.0f} "
                f"{avg['wheat_spend']:>+10.0f}"
            )

    priced_records = json.loads(PRICE_TELEMETRY.read_text(encoding="utf-8"))
    for group, seeds in groups.items():
        print(f"\n{group.upper()} market prices")
        print("day   WHEAT  MELON   MILK")
        selected = [record for record in priced_records if int(record["seed"]) in seeds]
        for day in (5, 6, 7, 8, 10, 15, 20, 29):
            rows = [
                next(item for item in record["days"] if int(item["day"]) == day)["a"]
                for record in selected
            ]
            print(
                f"{day:>3} "
                f"{mean([float(row['prices'].get('WHEAT', 0)) for row in rows]):>7.2f} "
                f"{mean([float(row['prices'].get('MELON', 0)) for row in rows]):>7.2f} "
                f"{mean([float(row['prices'].get('MILK', 0)) for row in rows]):>7.2f}"
            )


if __name__ == "__main__":
    main()
