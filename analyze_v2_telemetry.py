"""Aggregate the frozen Baseline V2 radiography telemetry."""

import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path


PRODUCTS = (
    "WHEAT",
    "CARROT",
    "TOMATO",
    "STRAWBERRY",
    "MELON",
    "EGG",
    "MILK",
    "WOOL",
    "FERTILIZER",
)
CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
ANIMAL_PRODUCTS = {"GOOSE": "EGG", "COW": "MILK", "SHEEP": "WOOL"}
ACTION_TYPES = (
    "MOVE",
    "PLANT",
    "WATER",
    "HARVEST",
    "FERTILIZE",
    "FEED",
    "CARE",
    "DIG",
    "BUILD",
    "PICKUP",
    "DROP",
    "PLACE",
    "COLLECT_FERTILIZER",
    "PASS",
)


def mean(values):
    return statistics.mean(values) if values else 0.0


def median(values):
    return statistics.median(values) if values else 0.0


def percentile(values, probability):
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def final_candidate_snapshot(record):
    return record["days"][-1]["a"]


def aggregate_performance(csv_path):
    if csv_path is None:
        return None
    with csv_path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    margins_by_seed = defaultdict(list)
    for row in rows:
        margins_by_seed[int(row["seed"])].append(float(row["margin"]))
    paired = [mean(margins) for _, margins in sorted(margins_by_seed.items())]
    return {
        "games": len(rows),
        "win_rate": sum(row["result"] == "WIN" for row in rows) / len(rows),
        "mean_margin": mean([float(row["margin"]) for row in rows]),
        "paired_mean": mean(paired),
        "paired_median": median(paired),
        "positive_seeds": sum(value > 0 for value in paired),
        "negative_seeds": sum(value < 0 for value in paired),
        "neutral_seeds": sum(value == 0 for value in paired),
    }


def build_game_rows(records):
    rows = []
    for record in records:
        final = final_candidate_snapshot(record)
        row = {
            "seed": record["seed"],
            "seat": record["seat_a"],
            "max_money_replay_error": record["max_money_replay_error"],
            "final_money": final["money"],
            "sales_value": final["cumulative_sales_value"],
            "seed_spend": final["cumulative_seed_spend"],
            "product_spend": final["cumulative_product_spend"],
            "animal_spend": final["cumulative_animal_spend"],
            "land_spend": final["cumulative_land_spend"],
            "hire_spend": final["cumulative_hire_spend"],
            "land_purchase_days": ";".join(
                str(day) for day in final["land_purchase_days"]
            ),
            "hires": final["cumulative_hires"],
            "actions_available": final["cumulative_unit_actions_available"],
            "actions_used": final["cumulative_unit_actions_used"],
        }
        row["action_utilization"] = (
            row["actions_used"] / row["actions_available"]
            if row["actions_available"]
            else 0.0
        )
        for crop in CROPS:
            row[f"planted_{crop.lower()}"] = final[
                f"cumulative_planted_{crop.lower()}"
            ]
        for product in PRODUCTS:
            key = product.lower()
            row[f"revenue_{key}"] = final["cumulative_revenue_by_product"].get(
                product, 0.0
            )
            row[f"sold_units_{key}"] = final[
                "cumulative_sales_units_by_product"
            ].get(product, 0)
            row[f"harvested_{key}"] = final[
                "cumulative_harvested_by_product"
            ].get(product, 0)
        for animal in ANIMAL_PRODUCTS:
            key = animal.lower()
            row[f"bought_{key}"] = final[
                "cumulative_animals_bought_by_species"
            ].get(animal, 0)
            row[f"animal_spend_{key}"] = final[
                "cumulative_animal_spend_by_species"
            ].get(animal, 0.0)
            row[f"production_{key}"] = final[
                "cumulative_animal_production_by_species"
            ].get(animal, 0)
        rows.append(row)
    return rows


def build_game_day_rows(records):
    rows = []
    for record in records:
        for day_snapshot in record["days"]:
            candidate = day_snapshot["a"]
            day_key = str(int(day_snapshot["day"]))
            row = {
                "seed": record["seed"],
                "seat": record["seat_a"],
                "day": int(day_snapshot["day"]),
                "cash": candidate["money"],
                "available_tiles": candidate["available_tiles"],
                "productive_tiles": candidate["productive_tiles"],
                "land_utilization": candidate["land_utilization"],
                "quadrants": candidate["quadrants"],
                "cumulative_sales_value": candidate["cumulative_sales_value"],
                "cumulative_seed_spend": candidate["cumulative_seed_spend"],
                "cumulative_product_spend": candidate["cumulative_product_spend"],
                "cumulative_animal_spend": candidate["cumulative_animal_spend"],
                "cumulative_land_spend": candidate["cumulative_land_spend"],
                "cumulative_hire_spend": candidate["cumulative_hire_spend"],
                "hires_today": candidate["hires_by_day"].get(day_key, 0),
                "actions_available_today": candidate["actions_available_by_day"].get(
                    day_key, 0
                ),
                "actions_used_today": candidate["actions_used_by_day"].get(day_key, 0),
            }
            for crop in CROPS:
                row[f"cumulative_planted_{crop.lower()}"] = candidate[
                    f"cumulative_planted_{crop.lower()}"
                ]
            for product in PRODUCTS:
                row[f"cumulative_revenue_{product.lower()}"] = candidate[
                    "cumulative_revenue_by_product"
                ].get(product, 0.0)
                row[f"cumulative_sold_units_{product.lower()}"] = candidate[
                    "cumulative_sales_units_by_product"
                ].get(product, 0)
            day_actions = candidate["actions_issued_by_type_by_day"].get(day_key, {})
            for action_type in ACTION_TYPES:
                row[f"issued_{action_type.lower()}_today"] = day_actions.get(
                    action_type, 0
                )
            rows.append(row)
    return rows


def aggregate_daily(records):
    values = defaultdict(lambda: defaultdict(list))
    actions = defaultdict(lambda: {"available": 0, "used": 0, "hires": 0})
    for record in records:
        final = final_candidate_snapshot(record)
        for day_snapshot in record["days"]:
            day = int(day_snapshot["day"])
            candidate = day_snapshot["a"]
            for field in (
                "money",
                "available_tiles",
                "productive_tiles",
                "land_utilization",
                "quadrants",
                "cumulative_seed_spend",
                "cumulative_product_spend",
                "cumulative_animal_spend",
                "cumulative_land_spend",
                "cumulative_hire_spend",
                "cumulative_sales_value",
            ):
                values[day][field].append(float(candidate[field]))
        for day, available in final["actions_available_by_day"].items():
            actions[int(day)]["available"] += int(available)
        for day, used in final["actions_used_by_day"].items():
            actions[int(day)]["used"] += int(used)
        for day, hires in final["hires_by_day"].items():
            actions[int(day)]["hires"] += int(hires)

    daily = []
    for day in sorted(values):
        day_values = values[day]
        available = actions[day]["available"]
        used = actions[day]["used"]
        daily.append(
            {
                "day": day,
                "mean_cash": mean(day_values["money"]),
                "median_cash": median(day_values["money"]),
                "p10_cash": percentile(day_values["money"], 0.10),
                "mean_available_tiles": mean(day_values["available_tiles"]),
                "mean_productive_tiles": mean(day_values["productive_tiles"]),
                "mean_land_utilization": mean(day_values["land_utilization"]),
                "games_above_90pct_land": sum(
                    value > 0.90 for value in day_values["land_utilization"]
                ),
                "mean_quadrants": mean(day_values["quadrants"]),
                "action_utilization": used / available if available else 0.0,
                "mean_hires": actions[day]["hires"] / len(records),
                "mean_cumulative_sales": mean(day_values["cumulative_sales_value"]),
                "mean_cumulative_seed_spend": mean(
                    day_values["cumulative_seed_spend"]
                ),
                "mean_cumulative_product_spend": mean(
                    day_values["cumulative_product_spend"]
                ),
                "mean_cumulative_animal_spend": mean(
                    day_values["cumulative_animal_spend"]
                ),
                "mean_cumulative_land_spend": mean(
                    day_values["cumulative_land_spend"]
                ),
                "mean_cumulative_hire_spend": mean(
                    day_values["cumulative_hire_spend"]
                ),
            }
        )
    return daily


def aggregate_summary(records, game_rows, daily, performance):
    finals = [final_candidate_snapshot(record) for record in records]
    total_revenue = sum(final["cumulative_sales_value"] for final in finals)
    revenue = {}
    for product in PRODUCTS:
        product_revenue = sum(
            final["cumulative_revenue_by_product"].get(product, 0.0)
            for final in finals
        )
        revenue[product] = {
            "total": product_revenue,
            "mean_per_game": product_revenue / len(records),
            "share": product_revenue / total_revenue if total_revenue else 0.0,
            "units_sold": sum(
                final["cumulative_sales_units_by_product"].get(product, 0)
                for final in finals
            ),
            "units_harvested": sum(
                final["cumulative_harvested_by_product"].get(product, 0)
                for final in finals
            ),
        }

    plantings = {
        crop: {
            "total": sum(final[f"cumulative_planted_{crop.lower()}"] for final in finals),
            "mean_per_game": mean(
                [final[f"cumulative_planted_{crop.lower()}"] for final in finals]
            ),
        }
        for crop in CROPS
    }

    animals = {}
    for animal, product in ANIMAL_PRODUCTS.items():
        bought = sum(
            final["cumulative_animals_bought_by_species"].get(animal, 0)
            for final in finals
        )
        spend = sum(
            final["cumulative_animal_spend_by_species"].get(animal, 0.0)
            for final in finals
        )
        production = sum(
            final["cumulative_animal_production_by_species"].get(animal, 0)
            for final in finals
        )
        product_revenue = revenue[product]["total"]
        animals[animal] = {
            "bought": bought,
            "mean_bought_per_game": bought / len(records),
            "purchase_spend": spend,
            "mean_purchase_spend_per_game": spend / len(records),
            "production_harvested": production,
            "product_revenue": product_revenue,
            "gross_revenue_minus_purchase_spend": product_revenue - spend,
        }

    expansion_days = [final["land_purchase_days"] for final in finals]
    expansions = []
    for index in range(max((len(days) for days in expansion_days), default=0)):
        days = [game_days[index] for game_days in expansion_days if len(game_days) > index]
        expansions.append(
            {
                "expansion_number": index + 1,
                "games_purchased": len(days),
                "purchase_rate": len(days) / len(records),
                "mean_day": mean(days),
                "median_day": median(days),
                "p10_day": percentile(days, 0.10),
                "p90_day": percentile(days, 0.90),
            }
        )

    action_types = defaultdict(int)
    for final in finals:
        for action_type, count in final["cumulative_actions_issued_by_type"].items():
            action_types[action_type] += count
    available = sum(final["cumulative_unit_actions_available"] for final in finals)
    used = sum(final["cumulative_unit_actions_used"] for final in finals)

    spend_fields = {
        "seed": "cumulative_seed_spend",
        "product": "cumulative_product_spend",
        "animal": "cumulative_animal_spend",
        "land": "cumulative_land_spend",
        "hire": "cumulative_hire_spend",
    }
    spending = {
        category: {
            "total": sum(final[field] for final in finals),
            "mean_per_game": mean([final[field] for final in finals]),
        }
        for category, field in spend_fields.items()
    }
    product_spending_by_item = {
        item: {
            "total": sum(
                final["cumulative_product_spend_by_item"].get(item, 0.0)
                for final in finals
            ),
            "mean_per_game": mean(
                [
                    final["cumulative_product_spend_by_item"].get(item, 0.0)
                    for final in finals
                ]
            ),
        }
        for item in ("WHEAT", "FERTILIZER")
    }

    return {
        "games": len(records),
        "seed_start": min(record["seed"] for record in records),
        "seed_end": max(record["seed"] for record in records),
        "max_money_replay_error": max(
            record["max_money_replay_error"] for record in records
        ),
        "performance": performance,
        "total_revenue": total_revenue,
        "mean_revenue_per_game": total_revenue / len(records),
        "revenue_by_product": revenue,
        "plantings": plantings,
        "animals": animals,
        "spending": spending,
        "product_spending_by_item": product_spending_by_item,
        "expansions": expansions,
        "workers": {
            "total_hires": sum(final["cumulative_hires"] for final in finals),
            "mean_hires_per_game": mean(
                [final["cumulative_hires"] for final in finals]
            ),
            "total_hire_spend": spending["hire"]["total"],
            "mean_hire_spend_per_game": spending["hire"]["mean_per_game"],
        },
        "actions": {
            "available": available,
            "used": used,
            "utilization": used / available if available else 0.0,
            "by_type": dict(sorted(action_types.items())),
        },
        "cash": {
            "mean_final": mean([row["final_money"] for row in game_rows]),
            "median_final": median([row["final_money"] for row in game_rows]),
            "minimum_daily_p10": min(row["p10_cash"] for row in daily),
        },
    }


def money(value):
    return f"${value:,.2f}"


def render_markdown(summary, daily):
    lines = [
        "# Baseline V2 TRAIN radiography",
        "",
        f"Frozen Baseline V2 over {summary['games']} games, seeds "
        f"{summary['seed_start']}–{summary['seed_end']}, both seats.",
        "",
        f"Maximum market replay cash error: {money(summary['max_money_replay_error'])}.",
    ]
    if summary["performance"] is not None:
        performance = summary["performance"]
        lines.extend([
            "",
            "## Benchmark performance",
            "",
            f"Win rate: {performance['win_rate']:.2%}; paired mean: "
            f"{money(performance['paired_mean'])}; paired median: "
            f"{money(performance['paired_median'])}; positive / negative / neutral "
            f"seeds: {performance['positive_seeds']} / "
            f"{performance['negative_seeds']} / {performance['neutral_seeds']}.",
        ])
    lines.extend([
        "",
        "## Revenue by product",
        "",
        "| Product | Total revenue | Mean/game | Share | Units sold | Units harvested |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for product, values in sorted(
        summary["revenue_by_product"].items(),
        key=lambda item: item[1]["total"],
        reverse=True,
    ):
        lines.append(
            f"| {product} | {money(values['total'])} | "
            f"{money(values['mean_per_game'])} | {values['share']:.2%} | "
            f"{values['units_sold']} | {values['units_harvested']} |"
        )

    lines.extend([
        "",
        "## Plantings",
        "",
        "| Crop | Total | Mean/game |",
        "|---|---:|---:|",
    ])
    for crop, values in sorted(
        summary["plantings"].items(), key=lambda item: item[1]["total"], reverse=True
    ):
        lines.append(
            f"| {crop} | {values['total']} | {values['mean_per_game']:.2f} |"
        )

    lines.extend([
        "",
        "## Animals",
        "",
        "| Animal | Bought | Mean/game | Purchase spend | Production | Product revenue | Gross revenue - purchase spend |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for animal, values in summary["animals"].items():
        lines.append(
            f"| {animal} | {values['bought']} | "
            f"{values['mean_bought_per_game']:.2f} | "
            f"{money(values['purchase_spend'])} | "
            f"{values['production_harvested']} | "
            f"{money(values['product_revenue'])} | "
            f"{money(values['gross_revenue_minus_purchase_spend'])} |"
        )

    lines.extend([
        "",
        "## Spending",
        "",
        "| Category | Total | Mean/game |",
        "|---|---:|---:|",
    ])
    for category, values in summary["spending"].items():
        lines.append(
            f"| {category} | {money(values['total'])} | "
            f"{money(values['mean_per_game'])} |"
        )

    lines.extend([
        "",
        "Product purchases:",
        "",
        "| Item | Total spend | Mean/game |",
        "|---|---:|---:|",
    ])
    for item, values in summary["product_spending_by_item"].items():
        lines.append(
            f"| {item} | {money(values['total'])} | "
            f"{money(values['mean_per_game'])} |"
        )

    lines.extend([
        "",
        "## Expansion timing",
        "",
        "| Expansion | Games | Rate | Mean day | Median | P10 | P90 |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for values in summary["expansions"]:
        lines.append(
            f"| {values['expansion_number']} | {values['games_purchased']} | "
            f"{values['purchase_rate']:.2%} | {values['mean_day']:.2f} | "
            f"{values['median_day']:.2f} | {values['p10_day']:.2f} | "
            f"{values['p90_day']:.2f} |"
        )

    actions = summary["actions"]
    lines.extend([
        "",
        "## Workers and actions",
        "",
        f"Mean hires/game: {summary['workers']['mean_hires_per_game']:.2f}; "
        f"mean hire spend/game: {money(summary['workers']['mean_hire_spend_per_game'])}.",
        "",
        f"Issued non-PASS actions / available action slots: {actions['used']:,} / "
        f"{actions['available']:,} ({actions['utilization']:.2%}).",
        "",
        "| Action type | Total issued | Mean/game |",
        "|---|---:|---:|",
    ])
    for action_type, count in sorted(
        actions["by_type"].items(), key=lambda item: item[1], reverse=True
    ):
        lines.append(
            f"| {action_type} | {count} | {count / summary['games']:.2f} |"
        )

    lines.extend([
        "",
        "## Daily land, cash, and action utilization",
        "",
        "Productive tiles are planted crop tiles plus occupied animal structures. "
        "Action utilization counts issued non-PASS unit actions, not guaranteed successful actions.",
        "",
        "| Day | Mean cash | Available tiles | Productive tiles | Land util. | Games >90% | Quadrants | Hires | Action util. |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in daily:
        lines.append(
            f"| {row['day']} | {money(row['mean_cash'])} | "
            f"{row['mean_available_tiles']:.2f} | "
            f"{row['mean_productive_tiles']:.2f} | "
            f"{row['mean_land_utilization']:.2%} | "
            f"{row['games_above_90pct_land']} | {row['mean_quadrants']:.2f} | "
            f"{row['mean_hires']:.2f} | {row['action_utilization']:.2%} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("telemetry", type=Path)
    parser.add_argument("--benchmark-csv", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    with args.telemetry.open(encoding="utf-8") as file:
        records = json.load(file)
    if not records:
        raise ValueError("La telemetría está vacía")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    game_rows = build_game_rows(records)
    game_day_rows = build_game_day_rows(records)
    daily = aggregate_daily(records)
    performance = aggregate_performance(args.benchmark_csv)
    summary = aggregate_summary(records, game_rows, daily, performance)

    write_csv(args.output_dir / "telemetry_games.csv", game_rows)
    write_csv(args.output_dir / "telemetry_game_days.csv", game_day_rows)
    write_csv(args.output_dir / "telemetry_daily.csv", daily)
    with (args.output_dir / "summary.json").open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)
    (args.output_dir / "SUMMARY.md").write_text(
        render_markdown(summary, daily), encoding="utf-8"
    )
    print(f"Games: {len(records)}")
    print(f"Summary: {(args.output_dir / 'SUMMARY.md').resolve()}")
    print(f"JSON: {(args.output_dir / 'summary.json').resolve()}")


if __name__ == "__main__":
    main()
