"""Compare promoted V9 (late floor 5) with its V8 control on opened telemetry."""

import csv
import json
import statistics
from pathlib import Path


ROOT = Path("benchmarks/workers_v3_animal_phase_hire_floor_train12")
VARIANTS = {"V8_control": ROOT / "floor_1.telemetry.json", "V9": ROOT / "floor_5.telemetry.json"}
KEY_DAYS = (8, 10, 12, 14, 15, 16, 17, 18, 20, 22, 25, 27, 29)


def mean(values):
    return statistics.fmean(values) if values else 0.0


def day_metrics(records, day):
    rows = []
    for record in records:
        snapshot = next(item["a"] for item in record["days"] if int(item["day"]) == day)
        action_types = snapshot.get("actions_issued_by_type_by_day", {}).get(str(day), {})
        rows.append(
            {
                "money": float(snapshot.get("money", 0)),
                "hires": float(snapshot.get("hires_today", 0)),
                "cows": float(snapshot.get("n_cow", 0)),
                "productive_tiles": float(snapshot.get("productive_tiles", 0)),
                "milk_revenue": float(snapshot.get("cumulative_revenue_by_product", {}).get("MILK", 0)),
                "wheat_spend": float(snapshot.get("cumulative_product_spend_by_item", {}).get("WHEAT", 0)),
                "available": float(snapshot.get("actions_available_by_day", {}).get(str(day), 0)),
                "used": float(snapshot.get("actions_used_by_day", {}).get(str(day), 0)),
                "feed": float(action_types.get("FEED", 0)),
                "care": float(action_types.get("CARE", 0)),
                "harvest": float(action_types.get("HARVEST", 0)),
                "fertilizer": float(action_types.get("COLLECT_FERTILIZER", 0)),
                "move": float(action_types.get("MOVE", 0)),
            }
        )
    return {field: mean([row[field] for row in rows]) for field in rows[0]}


def main():
    loaded = {
        name: json.loads(path.read_text(encoding="utf-8"))
        for name, path in VARIANTS.items()
    }
    summaries = {
        name: {day: day_metrics(records, day) for day in KEY_DAYS}
        for name, records in loaded.items()
    }
    fields = list(summaries["V9"][KEY_DAYS[0]])
    output = ROOT / "v9_radiography_by_day.csv"
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["day", *[f"v8_{field}" for field in fields], *[f"v9_{field}" for field in fields], *[f"delta_{field}" for field in fields]],
        )
        writer.writeheader()
        for day in KEY_DAYS:
            control = summaries["V8_control"][day]
            candidate = summaries["V9"][day]
            writer.writerow(
                {
                    "day": day,
                    **{f"v8_{field}": control[field] for field in fields},
                    **{f"v9_{field}": candidate[field] for field in fields},
                    **{f"delta_{field}": candidate[field] - control[field] for field in fields},
                }
            )

    print("day  d_money  d_hires  d_milk$  d_wheat$  d_feed  d_care  d_harvest  d_move")
    for day in KEY_DAYS:
        control = summaries["V8_control"][day]
        candidate = summaries["V9"][day]
        delta = {field: candidate[field] - control[field] for field in fields}
        print(
            f"{day:>3} {delta['money']:>+8.0f} {delta['hires']:>+8.2f} "
            f"{delta['milk_revenue']:>+8.0f} {delta['wheat_spend']:>+9.0f} "
            f"{delta['feed']:>+7.2f} {delta['care']:>+7.2f} "
            f"{delta['harvest']:>+10.2f} {delta['move']:>+7.2f}"
        )
    print(f"Saved: {output}")


if __name__ == "__main__":
    main()
