"""Turn-level Opening V1 radiography using already-open V15-compatible seeds."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from baselines.baseline_v15 import agent as baseline_v15_agent
from economy import CROP_DATA
from planner import Planner
from simulation import Simulator
from state import GameState
from telemetry import (
    _empty_flow,
    _normalized_action_type,
    _player_snapshot,
    _record_new_plantings,
    _record_unit_actions,
    _replay_market_step,
)


STARTING_CASH = 3000.0
CROPS = tuple(CROP_DATA)
SPEND_FIELDS = (
    "cumulative_seed_spend",
    "cumulative_hire_spend",
    "cumulative_animal_spend",
    "cumulative_product_spend",
    "cumulative_land_spend",
)


def _mean(values):
    return statistics.fmean(values) if values else 0.0


def _unit_actions(step, player, available):
    action = step[player].action
    action = action if isinstance(action, dict) else {}
    farmer = action.get("farmer", ["PASS"])
    hands = action.get("hands", [])
    hands = hands if isinstance(hands, list) else []
    result = [farmer]
    result.extend(
        hands[index] if index < len(hands) else ["PASS"]
        for index in range(max(0, available - 1))
    )
    return result, action.get("market", []) if isinstance(action.get("market", []), list) else []


def _investment(flow):
    return sum(float(flow[field]) for field in SPEND_FIELDS)


def _turn_rows_for_env(env, seed):
    flows = [_empty_flow(), _empty_flow()]
    counts_by_day = {}
    rows = []

    for index in range(1, len(env.steps)):
        previous = env.steps[index - 1]
        current = env.steps[index]
        previous_investment = [_investment(flow) for flow in flows]
        previous_spend = [
            {field: float(flow[field]) for field in SPEND_FIELDS}
            for flow in flows
        ]

        _record_unit_actions(previous, current, flows)
        replay_error = _replay_market_step(env, previous, current, flows)
        _record_new_plantings(previous, current, flows, counts_by_day)

        for player in range(2):
            before_obs = previous[player].observation
            day = int(before_obs.get("day", 0))
            hour = int(before_obs.get("hour", 0))
            if day > 5:
                continue
            before_farm = before_obs.get("farms", [])[player]
            after_obs = current[player].observation
            after_farm = after_obs.get("farms", [])[player]
            before_private = before_obs.get("private", {})
            after_private = after_obs.get("private", {})
            workers_before = 1 + len(before_farm.get("hands", []))
            workers_after = 1 + len(after_farm.get("hands", []))
            unit_actions, market_orders = _unit_actions(current, player, workers_before)
            action_types = [_normalized_action_type(action) for action in unit_actions]

            state = GameState.from_obs(before_obs)
            planner = Planner(state)
            tasks = planner._make_tasks(day, hour, state.days_left)
            target_crop = (
                "WHEAT"
                if day <= 2
                else planner.eco.best_crop_for_days(state.days_left) or "WHEAT"
            )
            market_crop = (
                "WHEAT"
                if day <= 3
                else planner.eco.best_crop_for_days(state.days_left) or "WHEAT"
            )

            seeds_before = before_private.get("seeds", {})
            total_seeds = sum(int(value) for value in seeds_before.values())
            current_target = workers_before * 3
            expanded_target = workers_before * 6
            seed_cost = int(CROP_DATA[market_crop]["seed"])
            hypothetical_buy = min(
                max(0, expanded_target - total_seeds),
                max(0, int((float(before_farm.get("money", 0)) - 100) // seed_cost)),
                8,
            )

            snapshot = _player_snapshot(after_obs, player, flows[player])
            investment = _investment(flows[player])
            row = {
                "seed": seed,
                "player": player,
                "day": day,
                "hour": hour,
                "turn": day * 24 + hour,
                "cash_before_market": float(before_farm.get("money", 0)),
                "cash_after_market": float(after_farm.get("money", 0)),
                "market_orders": json.dumps(market_orders, separators=(",", ":")),
                "market_order_count": len(market_orders),
                "market_order_limit": int(env.configuration.get("maxMarketOrdersPerTurn", 10)),
                "workers_before": workers_before,
                "workers_after": workers_after,
                "actions_available": workers_before,
                "actions_used": sum(value != "PASS" for value in action_types),
                "actions_pass": sum(value == "PASS" for value in action_types),
                **{f"actions_{name.lower()}": action_types.count(name) for name in (
                    "MOVE", "DIG", "PLANT", "WATER", "HARVEST", "PASS"
                )},
                "tasks_generated": len(tasks),
                "task_pressure_unserved_proxy": max(
                    0, len(tasks) - sum(value != "PASS" for value in action_types)
                ),
                "planner_target_crop": target_crop,
                "market_target_crop": market_crop,
                "current_seed_target": current_target,
                "expanded_seed_target_x6": expanded_target,
                "total_seeds_before": total_seeds,
                "hypothetical_buy_at_x6": hypothetical_buy,
                "empty_tiles_before": state.count_empty_tiles(),
                "legal_seed_crops": json.dumps(
                    [crop for crop, data in CROP_DATA.items() if data["seed"] <= state.money],
                    separators=(",", ":"),
                ),
                "legal_hire": state.money >= 1,
                "legal_land_by_cash": state.money >= 1000,
                "land_policy_allows": (
                    snapshot["productive_tiles"] >= 26 and state.days_left >= 15
                ),
                "productive_tiles": snapshot["productive_tiles"],
                "n_wheat": snapshot["n_wheat"],
                "n_carrot": snapshot["n_carrot"],
                "n_melon": snapshot["n_melon"],
                "seeds_wheat": int(after_private.get("seeds", {}).get("WHEAT", 0)),
                "seeds_carrot": int(after_private.get("seeds", {}).get("CARROT", 0)),
                "seeds_melon": int(after_private.get("seeds", {}).get("MELON", 0)),
                "price_wheat": snapshot["prices"].get("WHEAT", 0),
                "price_carrot": snapshot["prices"].get("CARROT", 0),
                "price_melon": snapshot["prices"].get("MELON", 0),
                "seed_spend_delta": float(flows[player]["cumulative_seed_spend"]) - previous_spend[player]["cumulative_seed_spend"],
                "hire_spend_delta": float(flows[player]["cumulative_hire_spend"]) - previous_spend[player]["cumulative_hire_spend"],
                "animal_spend_delta": float(flows[player]["cumulative_animal_spend"]) - previous_spend[player]["cumulative_animal_spend"],
                "product_spend_delta": float(flows[player]["cumulative_product_spend"]) - previous_spend[player]["cumulative_product_spend"],
                "infrastructure_spend_delta": float(flows[player]["cumulative_land_spend"]) - previous_spend[player]["cumulative_land_spend"],
                "productive_capital_deployed": investment,
                "initial_capital_deployed": min(STARTING_CASH, investment),
                "initial_capital_deployed_fraction": min(1.0, investment / STARTING_CASH),
                "investment_delta": investment - previous_investment[player],
                "cumulative_seeds_bought": json.dumps(
                    flows[player]["cumulative_seeds_bought_by_crop"],
                    sort_keys=True,
                    separators=(",", ":"),
                ),
                "cumulative_planted_wheat": flows[player]["cumulative_planted_wheat"],
                "cumulative_planted_carrot": flows[player]["cumulative_planted_carrot"],
                "cumulative_planted_melon": flows[player]["cumulative_planted_melon"],
                "market_replay_error": replay_error,
            }
            rows.append(row)
    return rows


def _run_seed(seed):
    env = Simulator(debug=False).run(
        baseline_v15_agent,
        baseline_v15_agent,
        seed=seed,
    )
    return _turn_rows_for_env(env, seed)


def _write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _first_time(rows, predicate):
    matches = [row for row in rows if predicate(row)]
    if not matches:
        return None
    row = min(matches, key=lambda value: value["turn"])
    return {"day": row["day"], "hour": row["hour"], "turn": row["turn"]}


def _summarize(rows):
    player_groups = {}
    for row in rows:
        player_groups.setdefault((row["seed"], row["player"]), []).append(row)

    per_game = []
    daily = []
    for (seed, player), game_rows in sorted(player_groups.items()):
        game_rows.sort(key=lambda row: row["turn"])
        per_game.append({
            "seed": seed,
            "player": player,
            "idle_cash_area_day0_5": sum(row["cash_after_market"] for row in game_rows),
            "first_melon": _first_time(game_rows, lambda row: row["n_melon"] > 0),
            "time_to_10_productive": _first_time(game_rows, lambda row: row["productive_tiles"] >= 10),
            "time_to_15_productive": _first_time(game_rows, lambda row: row["productive_tiles"] >= 15),
            "time_to_20_productive": _first_time(game_rows, lambda row: row["productive_tiles"] >= 20),
            "time_to_25_productive": _first_time(game_rows, lambda row: row["productive_tiles"] >= 25),
            "time_to_deploy_50pct": _first_time(game_rows, lambda row: row["initial_capital_deployed_fraction"] >= 0.50),
            "time_to_deploy_75pct": _first_time(game_rows, lambda row: row["initial_capital_deployed_fraction"] >= 0.75),
            "time_to_deploy_90pct": _first_time(game_rows, lambda row: row["initial_capital_deployed_fraction"] >= 0.90),
        })
        for day in range(6):
            day_rows = [row for row in game_rows if row["day"] == day]
            if not day_rows:
                continue
            daily.append({
                "seed": seed,
                "player": player,
                "day": day,
                "cash_start": day_rows[0]["cash_before_market"],
                "cash_end": day_rows[-1]["cash_after_market"],
                "cash_min": min(row["cash_after_market"] for row in day_rows),
                "cash_mean": _mean([row["cash_after_market"] for row in day_rows]),
                "idle_cash_area": sum(row["cash_after_market"] for row in day_rows),
                "seed_spend": sum(row["seed_spend_delta"] for row in day_rows),
                "hire_spend": sum(row["hire_spend_delta"] for row in day_rows),
                "animal_spend": sum(row["animal_spend_delta"] for row in day_rows),
                "product_spend": sum(row["product_spend_delta"] for row in day_rows),
                "infrastructure_spend": sum(row["infrastructure_spend_delta"] for row in day_rows),
                "workers_max": max(row["workers_after"] for row in day_rows),
                "actions_available": sum(row["actions_available"] for row in day_rows),
                "actions_used": sum(row["actions_used"] for row in day_rows),
                "actions_pass": sum(row["actions_pass"] for row in day_rows),
                "actions_move": sum(row["actions_move"] for row in day_rows),
                "actions_dig": sum(row["actions_dig"] for row in day_rows),
                "actions_plant": sum(row["actions_plant"] for row in day_rows),
                "actions_water": sum(row["actions_water"] for row in day_rows),
                "actions_harvest": sum(row["actions_harvest"] for row in day_rows),
                "task_pressure_unserved_proxy": sum(row["task_pressure_unserved_proxy"] for row in day_rows),
                "productive_tiles_end": day_rows[-1]["productive_tiles"],
                "wheat_planted_cumulative": day_rows[-1]["cumulative_planted_wheat"],
                "carrot_planted_cumulative": day_rows[-1]["cumulative_planted_carrot"],
                "melon_planted_cumulative": day_rows[-1]["cumulative_planted_melon"],
                "productive_capital_deployed_end": day_rows[-1]["productive_capital_deployed"],
            })

    aggregate_daily = []
    for day in range(6):
        values = [row for row in daily if row["day"] == day]
        aggregate_daily.append({
            "day": day,
            **{
                field: _mean([row[field] for row in values])
                for field in (
                    "cash_start", "cash_end", "cash_min", "cash_mean",
                    "idle_cash_area", "seed_spend", "hire_spend",
                    "animal_spend", "product_spend", "infrastructure_spend",
                    "workers_max", "actions_available", "actions_used",
                    "actions_pass", "actions_move", "actions_dig",
                    "actions_plant", "actions_water", "actions_harvest",
                    "task_pressure_unserved_proxy", "productive_tiles_end",
                    "wheat_planted_cumulative", "carrot_planted_cumulative",
                    "melon_planted_cumulative", "productive_capital_deployed_end",
                )
            },
        })

    def mean_time(field):
        values = [row[field]["turn"] for row in per_game if row[field] is not None]
        return _mean(values) if values else None

    summary = {
        "seeds": len({row["seed"] for row in rows}),
        "player_games": len(player_groups),
        "diagnostic_seed_range": [min(row["seed"] for row in rows), max(row["seed"] for row in rows)],
        "idle_cash_area_day0_5_mean": _mean([row["idle_cash_area_day0_5"] for row in per_game]),
        "idle_cash_area_day0_5_dollar_days_mean": _mean([row["idle_cash_area_day0_5"] for row in per_game]) / 24,
        "time_to_first_melon_turn_mean": mean_time("first_melon"),
        "time_to_10_productive_turn_mean": mean_time("time_to_10_productive"),
        "time_to_15_productive_turn_mean": mean_time("time_to_15_productive"),
        "time_to_20_productive_turn_mean": mean_time("time_to_20_productive"),
        "time_to_25_productive_turn_mean": mean_time("time_to_25_productive"),
        "time_to_deploy_50pct_turn_mean": mean_time("time_to_deploy_50pct"),
        "time_to_deploy_75pct_turn_mean": mean_time("time_to_deploy_75pct"),
        "time_to_deploy_90pct_turn_mean": mean_time("time_to_deploy_90pct"),
        "fraction_reaching_50pct_by_day5": _mean([row["time_to_deploy_50pct"] is not None for row in per_game]),
        "fraction_reaching_75pct_by_day5": _mean([row["time_to_deploy_75pct"] is not None for row in per_game]),
        "fraction_reaching_90pct_by_day5": _mean([row["time_to_deploy_90pct"] is not None for row in per_game]),
        "max_market_orders_seen": max(row["market_order_count"] for row in rows),
        "max_market_replay_error": max(row["market_replay_error"] for row in rows),
        "daily_mean": aggregate_daily,
    }
    return per_game, daily, summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed-start", type=int, default=89000)
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("benchmarks/opening_v1_v15_radiography"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    with ProcessPoolExecutor(max_workers=min(args.workers, args.seeds)) as executor:
        futures = {
            executor.submit(_run_seed, seed): seed
            for seed in range(args.seed_start, args.seed_start + args.seeds)
        }
        for future in as_completed(futures):
            rows.extend(future.result())
    rows.sort(key=lambda row: (row["seed"], row["player"], row["turn"]))
    per_game, daily, summary = _summarize(rows)
    _write_csv(args.output_dir / "turns_day0_5.csv", rows)
    _write_csv(args.output_dir / "daily_by_player_game.csv", daily)
    (args.output_dir / "per_game_thresholds.json").write_text(
        json.dumps(per_game, indent=2) + "\n", encoding="utf-8"
    )
    (args.output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
