"""Aggregate the pre-registered frozen V5-vs-V4 diagnostic replay."""

from __future__ import annotations

import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "benchmarks" / "baseline_v5_radiography_train12"
RAW_CSV = OUT / "v5_vs_v4_seed_1000_1011.csv"
TELEMETRY_JSON = OUT / "v5_vs_v4_seed_1000_1011.telemetry.json"

CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
PRODUCTS = CROPS + ("EGG", "MILK", "WOOL", "FERTILIZER")
ACTIONS = (
    "MOVE",
    "DIG",
    "PLANT",
    "WATER",
    "HARVEST",
    "PASS",
    "BUILD",
    "FEED",
    "CARE",
    "COLLECT_FERTILIZER",
)
KEY_DAYS = {0, 3, 4, 5, 6, 8, 10, 15, 29}
PHASES = (
    ("bootstrap", 0, 3),
    ("melon_hiring", 4, 8),
    ("midgame", 9, 15),
    ("late", 16, 29),
)


def mean(values):
    return statistics.fmean(values) if values else 0.0


def mapping_value(snapshot, field, key):
    return float(snapshot.get(field, {}).get(str(key), 0) or 0)


def product_value(snapshot, field, product):
    return float(snapshot.get(field, {}).get(product, 0) or 0)


def flatten_snapshot(snapshot, day):
    hires_day = mapping_value(snapshot, "hires_by_day", day)
    available = mapping_value(snapshot, "actions_available_by_day", day)
    used = mapping_value(snapshot, "actions_used_by_day", day)
    day_actions = snapshot.get("actions_issued_by_type_by_day", {}).get(
        str(day), {}
    )
    row = {
        "money": float(snapshot.get("money", 0) or 0),
        "workers_day": 1 + hires_day,
        "hires_day": hires_day,
        "cumulative_hires": float(snapshot.get("cumulative_hires", 0) or 0),
        "cumulative_hire_spend": float(
            snapshot.get("cumulative_hire_spend", 0) or 0
        ),
        "available_tiles": float(snapshot.get("available_tiles", 0) or 0),
        "productive_tiles": float(snapshot.get("productive_tiles", 0) or 0),
        "land_utilization": float(snapshot.get("land_utilization", 0) or 0),
        "quadrants": float(snapshot.get("quadrants", 0) or 0),
        "cumulative_land_spend": float(
            snapshot.get("cumulative_land_spend", 0) or 0
        ),
        "cumulative_seed_spend": float(
            snapshot.get("cumulative_seed_spend", 0) or 0
        ),
        "cumulative_sales_value": float(
            snapshot.get("cumulative_sales_value", 0) or 0
        ),
        "actions_available_day": available,
        "actions_used_day": used,
        "actions_unused_day": available - used,
        "action_utilization_day": used / available if available else 0.0,
    }
    for crop in CROPS:
        low = crop.lower()
        row[f"n_{low}"] = float(snapshot.get(f"n_{low}", 0) or 0)
        row[f"cumulative_planted_{low}"] = float(
            snapshot.get(f"cumulative_planted_{low}", 0) or 0
        )
    for action in ACTIONS:
        row[f"actions_{action.lower()}_day"] = float(
            day_actions.get(action, 0) or 0
        )
    for product in PRODUCTS:
        low = product.lower()
        row[f"cumulative_sales_units_{low}"] = product_value(
            snapshot, "cumulative_sales_units_by_product", product
        )
        row[f"cumulative_revenue_{low}"] = product_value(
            snapshot, "cumulative_revenue_by_product", product
        )
    return row


def add_daily_increments(rows):
    cumulative_fields = [
        "cumulative_hires",
        "cumulative_hire_spend",
        "cumulative_land_spend",
        "cumulative_seed_spend",
        "cumulative_sales_value",
        *(f"cumulative_planted_{crop.lower()}" for crop in CROPS),
        *(f"cumulative_sales_units_{product.lower()}" for product in PRODUCTS),
        *(f"cumulative_revenue_{product.lower()}" for product in PRODUCTS),
    ]
    previous = defaultdict(float)
    for row in sorted(rows, key=lambda item: item["day"]):
        for field in cumulative_fields:
            row[field.replace("cumulative_", "daily_")] = row[field] - previous[field]
            previous[field] = row[field]


def aggregate_daily(game_rows):
    grouped = defaultdict(list)
    for row in game_rows:
        grouped[(row["day"], row["side"])].append(row)

    metric_names = sorted(
        key for key in game_rows[0] if key not in {"game", "seed", "seat_a", "day", "side"}
    )
    output = []
    for day in sorted({key[0] for key in grouped}):
        candidate = grouped[(day, "v5")]
        opponent = grouped[(day, "v4")]
        row = {"day": day}
        for metric in metric_names:
            a = mean([value[metric] for value in candidate])
            b = mean([value[metric] for value in opponent])
            row[f"v5_{metric}"] = a
            row[f"v4_{metric}"] = b
            row[f"delta_{metric}"] = a - b
        output.append(row)
    return output


def aggregate_phases(game_rows):
    metrics_to_sum = (
        "daily_hires",
        "daily_hire_spend",
        "daily_seed_spend",
        "daily_sales_value",
        "actions_available_day",
        "actions_used_day",
        "actions_unused_day",
        *(f"actions_{action.lower()}_day" for action in ACTIONS),
        *(f"daily_planted_{crop.lower()}" for crop in CROPS),
    )
    rows = []
    for phase, start, end in PHASES:
        for side in ("v5", "v4"):
            games = defaultdict(list)
            for row in game_rows:
                if row["side"] == side and start <= row["day"] <= end:
                    games[row["game"]].append(row)
            summary = {"phase": phase, "side": side, "start_day": start, "end_day": end}
            for metric in metrics_to_sum:
                summary[metric] = mean(
                    [sum(day[metric] for day in values) for values in games.values()]
                )
            for metric in ("money", "productive_tiles", "land_utilization", "workers_day"):
                summary[f"mean_{metric}"] = mean(
                    [mean([day[metric] for day in values]) for values in games.values()]
                )
            rows.append(summary)
    return rows


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def paired_summary():
    with RAW_CSV.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 24:
        raise ValueError(f"Expected 24 raw games, found {len(rows)}")
    by_seed = defaultdict(list)
    for row in rows:
        by_seed[int(row["seed"])].append(float(row["margin"]))
    paired = [mean(by_seed[seed]) for seed in sorted(by_seed)]
    sd = statistics.stdev(paired) if len(paired) > 1 else 0.0
    half = 1.96 * sd / math.sqrt(len(paired)) if paired else 0.0
    ordered = sorted(paired)
    trimmed = ordered[1:-1] if len(ordered) > 2 else ordered
    return {
        "paired_mean": mean(paired),
        "paired_trimmed_mean": mean(trimmed),
        "paired_median": statistics.median(paired),
        "lcb95_normal": mean(paired) - half,
        "positive": sum(value > 0 for value in paired),
        "negative": sum(value < 0 for value in paired),
        "neutral": sum(value == 0 for value in paired),
        "worst": min(paired),
        "best": max(paired),
    }


def main():
    if not RAW_CSV.exists() or not TELEMETRY_JSON.exists():
        raise SystemExit(
            "Run the pre-registered benchmark first; raw CSV or telemetry is missing."
        )
    records = json.loads(TELEMETRY_JSON.read_text(encoding="utf-8"))
    if len(records) != 24:
        raise ValueError(f"Expected 24 telemetry records, found {len(records)}")
    expected = {(seed, seat) for seed in range(1000, 1012) for seat in (0, 1)}
    actual = {(int(record["seed"]), int(record["seat_a"])) for record in records}
    if actual != expected:
        raise ValueError("Telemetry does not exactly cover seeds 1000–1011, both seats")

    game_rows = []
    first_expansions = {"v5": [], "v4": []}
    peak_productive = {"v5": [], "v4": []}
    max_replay_error = 0.0
    for game_index, record in enumerate(records):
        max_replay_error = max(
            max_replay_error, float(record.get("max_money_replay_error", 0) or 0)
        )
        per_game = {"v5": [], "v4": []}
        for daily in record["days"]:
            for side, source in (("v5", "a"), ("v4", "b")):
                row = {
                    "game": game_index,
                    "seed": int(record["seed"]),
                    "seat_a": int(record["seat_a"]),
                    "day": int(daily["day"]),
                    "side": side,
                    **flatten_snapshot(daily[source], int(daily["day"])),
                }
                per_game[side].append(row)
        for side, rows in per_game.items():
            add_daily_increments(rows)
            game_rows.extend(rows)
            days = record["days"]
            source = "a" if side == "v5" else "b"
            purchases = days[-1][source].get("land_purchase_days", [])
            first_expansions[side].append(min(purchases) if purchases else None)
            peak_productive[side].append(max(row["productive_tiles"] for row in rows))

    daily = aggregate_daily(game_rows)
    phases = aggregate_phases(game_rows)
    write_csv(OUT / "daily_summary.csv", daily)
    write_csv(OUT / "key_days.csv", [row for row in daily if row["day"] in KEY_DAYS])
    write_csv(OUT / "phase_summary.csv", phases)

    summary = {
        "scope": {
            "candidate": "frozen baseline_v5",
            "opponent": "frozen baseline_v4",
            "seeds": "1000-1011 reused TRAIN diagnostic only",
            "games": 24,
        },
        "paired": paired_summary(),
        "telemetry": {
            "max_money_replay_error": max_replay_error,
            "first_expansion_day": {
                side: {
                    "rate": sum(value is not None for value in values) / len(values),
                    "mean_when_expanded": mean(
                        [value for value in values if value is not None]
                    ),
                }
                for side, values in first_expansions.items()
            },
            "peak_productive_tiles": {
                side: mean(values) for side, values in peak_productive.items()
            },
        },
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
