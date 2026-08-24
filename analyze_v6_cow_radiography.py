"""Summarize V6 Cow economics from already-open Animals V2B telemetry."""

import csv
import json
import statistics
from pathlib import Path


SOURCE = Path("benchmarks/animals_v2b_logistics_cows_train12")
OUTPUT = Path("benchmarks/baseline_v6_cow_radiography_train12")
VARIANTS = {
    "V5_control": SOURCE / "max_cows_0.telemetry.json",
    "V6_cows5": SOURCE / "max_cows_5.telemetry.json",
}


def mean(values):
    return statistics.fmean(values) if values else 0.0


def nested(snapshot, field, item=None):
    value = snapshot.get(field, {})
    return float(value.get(item, 0)) if item is not None else float(value or 0)


def load(path):
    records = json.loads(path.read_text(encoding="utf-8"))
    expected = {(seed, seat) for seed in range(14000, 14012) for seat in (0, 1)}
    actual = {(int(row["seed"]), int(row["seat_a"])) for row in records}
    if len(records) != 24 or actual != expected:
        raise ValueError(f"Unexpected telemetry coverage: {path}")
    return records


def game_summary(record):
    days = sorted(record["days"], key=lambda row: int(row["day"]))
    snapshots = [row["a"] for row in days]
    final = snapshots[-1]
    bought_series = [
        nested(row, "cumulative_animals_bought_by_species", "COW")
        for row in snapshots
    ]
    live_series = [float(row.get("n_cow", 0)) for row in snapshots]
    first_purchase = next(
        (int(day["day"]) for day, bought in zip(days, bought_series) if bought > 0),
        None,
    )
    first_live = next(
        (int(day["day"]) for day, live in zip(days, live_series) if live > 0),
        None,
    )
    actions = final.get("cumulative_actions_issued_by_type", {})
    bought = bought_series[-1]
    max_live = max(live_series)
    milk_revenue = nested(final, "cumulative_revenue_by_product", "MILK")
    fertilizer_revenue = nested(final, "cumulative_revenue_by_product", "FERTILIZER")
    animal_spend = nested(final, "cumulative_animal_spend_by_species", "COW")
    wheat_spend = nested(final, "cumulative_product_spend_by_item", "WHEAT")
    observed_live_drops = sum(
        max(0.0, prior - current)
        for prior, current in zip(live_series, live_series[1:])
    )
    return {
        "seed": int(record["seed"]),
        "seat": int(record["seat_a"]),
        "first_purchase_day": first_purchase,
        "first_live_day": first_live,
        "cow_bought": bought,
        "max_live_cows": max_live,
        "replacement_proxy": max(0.0, bought - max_live),
        "observed_live_drops": observed_live_drops,
        "cow_days": sum(live_series),
        "cow_spend": animal_spend,
        "milk_harvested": nested(final, "cumulative_harvested_by_product", "MILK"),
        "milk_revenue": milk_revenue,
        "fertilizer_harvested": nested(final, "cumulative_harvested_by_product", "FERTILIZER"),
        "fertilizer_revenue": fertilizer_revenue,
        "wheat_spend": wheat_spend,
        "direct_cash_return": milk_revenue + fertilizer_revenue - animal_spend - wheat_spend,
        "feed_actions": float(actions.get("FEED", 0)),
        "care_actions": float(actions.get("CARE", 0)),
        "collect_fertilizer_actions": float(actions.get("COLLECT_FERTILIZER", 0)),
        "move_actions": float(actions.get("MOVE", 0)),
        "final_money": float(final.get("money", 0)),
        "peak_productive_tiles": max(float(row.get("productive_tiles", 0)) for row in snapshots),
    }


def aggregate_games(rows):
    numeric = [key for key in rows[0] if key not in {"seed", "seat"}]
    result = {}
    for key in numeric:
        values = [row[key] for row in rows if row[key] is not None]
        result[key] = mean(values)
    return result


def daily_rows(variant, records):
    by_day = {}
    for record in records:
        for day in record["days"]:
            by_day.setdefault(int(day["day"]), []).append(day["a"])
    rows = []
    for day, snapshots in sorted(by_day.items()):
        rows.append({
            "variant": variant,
            "day": day,
            "money_mean": mean([float(row.get("money", 0)) for row in snapshots]),
            "live_cows_mean": mean([float(row.get("n_cow", 0)) for row in snapshots]),
            "cows_bought_mean": mean([
                nested(row, "cumulative_animals_bought_by_species", "COW")
                for row in snapshots
            ]),
            "milk_harvested_mean": mean([
                nested(row, "cumulative_harvested_by_product", "MILK")
                for row in snapshots
            ]),
            "milk_revenue_mean": mean([
                nested(row, "cumulative_revenue_by_product", "MILK")
                for row in snapshots
            ]),
            "fertilizer_harvested_mean": mean([
                nested(row, "cumulative_harvested_by_product", "FERTILIZER")
                for row in snapshots
            ]),
            "fertilizer_revenue_mean": mean([
                nested(row, "cumulative_revenue_by_product", "FERTILIZER")
                for row in snapshots
            ]),
            "cow_spend_mean": mean([
                nested(row, "cumulative_animal_spend_by_species", "COW")
                for row in snapshots
            ]),
            "wheat_spend_mean": mean([
                nested(row, "cumulative_product_spend_by_item", "WHEAT")
                for row in snapshots
            ]),
            "productive_tiles_mean": mean([
                float(row.get("productive_tiles", 0)) for row in snapshots
            ]),
        })
    return rows


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def money(value):
    return f"${value:,.2f}"


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    records = {name: load(path) for name, path in VARIANTS.items()}
    games = {
        name: [game_summary(record) for record in variant_records]
        for name, variant_records in records.items()
    }
    aggregates = {name: aggregate_games(rows) for name, rows in games.items()}
    daily = [
        row
        for name, variant_records in records.items()
        for row in daily_rows(name, variant_records)
    ]
    game_rows = [dict(variant=name, **row) for name, rows in games.items() for row in rows]
    aggregate_rows = [dict(variant=name, **row) for name, row in aggregates.items()]
    write_csv(OUTPUT / "games.csv", game_rows)
    write_csv(OUTPUT / "daily.csv", daily)
    write_csv(OUTPUT / "aggregate.csv", aggregate_rows)

    v5, v6 = aggregates["V5_control"], aggregates["V6_cows5"]
    summary = f"""# Baseline V6 Cow radiography — reused TRAIN12

Diagnostic only, using the already-open paired telemetry for seeds 14000–14011.
No new seed or policy parameter was opened.

## Cow pipeline

| Metric per game | V5 control | V6 Cow capacity 5 |
|---|---:|---:|
| First purchase day | — | {v6['first_purchase_day']:.2f} |
| First live day | — | {v6['first_live_day']:.2f} |
| Cows bought | {v5['cow_bought']:.2f} | {v6['cow_bought']:.2f} |
| Maximum live Cows | {v5['max_live_cows']:.2f} | {v6['max_live_cows']:.2f} |
| Replacement proxy | {v5['replacement_proxy']:.2f} | {v6['replacement_proxy']:.2f} |
| Observed daily live-count drops | {v5['observed_live_drops']:.2f} | {v6['observed_live_drops']:.2f} |
| Cow-days | {v5['cow_days']:.2f} | {v6['cow_days']:.2f} |

## Economics and load

| Metric per game | V5 control | V6 Cow capacity 5 | Delta |
|---|---:|---:|---:|
| Cow spend | {money(v5['cow_spend'])} | {money(v6['cow_spend'])} | {money(v6['cow_spend'] - v5['cow_spend'])} |
| Wheat product spend | {money(v5['wheat_spend'])} | {money(v6['wheat_spend'])} | {money(v6['wheat_spend'] - v5['wheat_spend'])} |
| Milk harvested | {v5['milk_harvested']:.2f} | {v6['milk_harvested']:.2f} | {v6['milk_harvested'] - v5['milk_harvested']:+.2f} |
| Milk revenue | {money(v5['milk_revenue'])} | {money(v6['milk_revenue'])} | {money(v6['milk_revenue'] - v5['milk_revenue'])} |
| Fertilizer harvested | {v5['fertilizer_harvested']:.2f} | {v6['fertilizer_harvested']:.2f} | {v6['fertilizer_harvested'] - v5['fertilizer_harvested']:+.2f} |
| Fertilizer revenue | {money(v5['fertilizer_revenue'])} | {money(v6['fertilizer_revenue'])} | {money(v6['fertilizer_revenue'] - v5['fertilizer_revenue'])} |
| Direct cash return* | {money(v5['direct_cash_return'])} | {money(v6['direct_cash_return'])} | {money(v6['direct_cash_return'] - v5['direct_cash_return'])} |
| FEED actions | {v5['feed_actions']:.2f} | {v6['feed_actions']:.2f} | {v6['feed_actions'] - v5['feed_actions']:+.2f} |
| CARE actions | {v5['care_actions']:.2f} | {v6['care_actions']:.2f} | {v6['care_actions'] - v5['care_actions']:+.2f} |
| COLLECT_FERTILIZER actions | {v5['collect_fertilizer_actions']:.2f} | {v6['collect_fertilizer_actions']:.2f} | {v6['collect_fertilizer_actions'] - v5['collect_fertilizer_actions']:+.2f} |
| MOVE actions | {v5['move_actions']:.2f} | {v6['move_actions']:.2f} | {v6['move_actions'] - v5['move_actions']:+.2f} |
| Peak productive tiles | {v5['peak_productive_tiles']:.2f} | {v6['peak_productive_tiles']:.2f} | {v6['peak_productive_tiles'] - v5['peak_productive_tiles']:+.2f} |

\* Milk revenue + Fertilizer revenue - Cow purchases - purchased Wheat. This
accounting diagnostic excludes crop opportunity cost and market interaction;
causal value remains the paired benchmark margin (+$5,566.92 on these seeds).
"""
    (OUTPUT / "SUMMARY.md").write_text(summary, encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    main()
