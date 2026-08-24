"""Compare legacy and near-shed pasture layout telemetry on opened seeds."""

import json
import statistics
from pathlib import Path


SOURCES = {
    "control": Path("benchmarks/v27_radiography/telemetry.json"),
    "near": Path("benchmarks/v27_radiography/near_shed_telemetry.json"),
}
FIELDS = (
    "money", "productive_tiles", "n_wheat", "n_melon", "n_cow",
    "cumulative_sales_value", "cumulative_seed_spend",
    "cumulative_product_spend", "cumulative_animal_spend",
    "cumulative_harvested_by_product.MILK",
    "cumulative_harvested_by_product.FERTILIZER",
    "cumulative_planted_wheat", "cumulative_planted_melon",
)
ACTIONS = (
    "MOVE", "PASS", "FEED", "CARE", "HARVEST", "COLLECT_FERTILIZER",
    "PLANT", "WATER", "BUILD_PASTURE", "PICKUP", "PLACE", "DROP",
)


def mean(values):
    return statistics.fmean(values) if values else 0.0


def nested(snapshot, field):
    value = snapshot
    for key in field.split("."):
        value = value.get(key, {}) if isinstance(value, dict) else 0
    return float(value or 0)


def summarize(path):
    records = json.loads(path.read_text(encoding="utf-8"))
    final = [record["days"][-1]["a"] for record in records]
    result = {field: mean([nested(row, field) for row in final]) for field in FIELDS}
    for action in ACTIONS:
        result[action] = mean([
            sum(
                float(day["a"].get("actions_issued_by_type_by_day", {})
                      .get(str(day["day"]), {}).get(action, 0))
                for day in record["days"]
            )
            for record in records
        ])
    return result


def main():
    summaries = {name: summarize(path) for name, path in SOURCES.items()}
    print("metric control near delta")
    for field in (*FIELDS, *ACTIONS):
        control = summaries["control"][field]
        near = summaries["near"][field]
        print(f"{field:45} {control:10.2f} {near:10.2f} {near-control:+10.2f}")


if __name__ == "__main__":
    main()
