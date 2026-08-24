"""Summarize an exact-control champion radiography on already-open seeds."""

import argparse
import csv
import json
import statistics
from pathlib import Path


DEFAULT_SOURCE = Path("benchmarks/v27_radiography/telemetry.json")
KEY_DAYS = (0, 3, 4, 5, 6, 8, 10, 15, 20, 23, 24, 25, 26, 27, 28, 29)


def mean(values):
    return statistics.fmean(values) if values else 0.0


def value(snapshot, key, child=None):
    raw = snapshot.get(key, {})
    if child is not None:
        raw = raw.get(child, 0)
    return float(raw or 0)


def metrics(snapshot, day):
    actions = snapshot.get("actions_issued_by_type_by_day", {}).get(str(day), {})
    return {
        "money": value(snapshot, "money"),
        "workers": 1 + value(snapshot, "cumulative_hires"),
        "productive_tiles": value(snapshot, "productive_tiles"),
        "wheat_planted": value(snapshot, "cumulative_planted_wheat"),
        "carrot_planted": value(snapshot, "cumulative_planted_carrot"),
        "melon_planted": value(snapshot, "cumulative_planted_melon"),
        "cows": value(snapshot, "n_cow"),
        "wheat_bought": value(snapshot, "cumulative_product_spend_by_item", "WHEAT"),
        "product_spend": value(snapshot, "cumulative_product_spend"),
        "seed_spend": value(snapshot, "cumulative_seed_spend"),
        "animal_spend": value(snapshot, "cumulative_animal_spend"),
        "hire_spend": value(snapshot, "cumulative_hire_spend"),
        "sales": value(snapshot, "cumulative_sales_value"),
        "wheat_harvested": value(snapshot, "cumulative_harvested_by_product", "WHEAT"),
        "milk_harvested": value(snapshot, "cumulative_harvested_by_product", "MILK"),
        "fertilizer_harvested": value(snapshot, "cumulative_harvested_by_product", "FERTILIZER"),
        "wheat_sold": value(snapshot, "cumulative_sales_units_by_product", "WHEAT"),
        "milk_revenue": value(snapshot, "cumulative_revenue_by_product", "MILK"),
        "fertilizer_revenue": value(snapshot, "cumulative_revenue_by_product", "FERTILIZER"),
        "orders": value(snapshot, "cumulative_market_orders_issued"),
        "buy_product_orders": value(snapshot, "cumulative_market_orders_by_type", "BUY_PRODUCT"),
        "feed": float(actions.get("FEED", 0)),
        "care": float(actions.get("CARE", 0)),
        "harvest_actions": float(actions.get("HARVEST", 0)),
        "collect_fertilizer": float(actions.get("COLLECT_FERTILIZER", 0)),
        "move": float(actions.get("MOVE", 0)),
        "pass": float(actions.get("PASS", 0)),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or args.source.with_name("by_day.csv")
    records = json.loads(args.source.read_text(encoding="utf-8"))
    rows = []
    for record in records:
        for item in record["days"]:
            day = int(item["day"])
            rows.append({"day": day, **metrics(item["a"], day)})
    aggregate = []
    for day in sorted({row["day"] for row in rows}):
        day_rows = [row for row in rows if row["day"] == day]
        aggregate.append({
            "day": day,
            **{
                key: mean([row[key] for row in day_rows])
                for key in rows[0]
                if key != "day"
            },
        })
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(aggregate[0]))
        writer.writeheader()
        writer.writerows(aggregate)

    print("day money tiles wheat carrot melon cows wheat$ feed milk fert wheatSold BUY pass")
    for row in aggregate:
        if row["day"] not in KEY_DAYS:
            continue
        print(
            f"{row['day']:>2.0f} {row['money']:>7.0f} {row['productive_tiles']:>5.1f} "
            f"{row['wheat_planted']:>5.1f} {row['carrot_planted']:>6.1f} "
            f"{row['melon_planted']:>5.1f} {row['cows']:>4.1f} "
            f"{row['wheat_bought']:>7.0f} {row['feed']:>4.1f} "
            f"{row['milk_harvested']:>5.1f} {row['fertilizer_harvested']:>5.1f} "
            f"{row['wheat_sold']:>8.1f} {row['buy_product_orders']:>3.0f} "
            f"{row['pass']:>4.1f}"
        )
    final = aggregate[-1]
    print("\nFinal cumulative/action totals (mean per agent-side):")
    for key in (
        "money", "seed_spend", "product_spend", "animal_spend", "hire_spend",
        "sales", "wheat_planted", "carrot_planted", "melon_planted",
        "wheat_harvested", "milk_harvested", "fertilizer_harvested",
        "wheat_sold", "milk_revenue", "fertilizer_revenue", "orders",
        "buy_product_orders",
    ):
        print(f"  {key}: {final[key]:.2f}")
    for action in ("feed", "care", "harvest_actions", "collect_fertilizer", "move", "pass"):
        print(f"  {action}: {sum(row[action] for row in aggregate):.2f}")
    print(f"Saved: {output}")


if __name__ == "__main__":
    main()
