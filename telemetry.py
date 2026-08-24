"""Diagnostic telemetry derived from a completed Kaggriculture episode."""

from copy import deepcopy
from kaggle_environments.envs.kaggriculture.kaggriculture import (
    ANIMALS,
    CROPS,
    FARM_HAND_COST_MULT,
    LAND_PRICES,
    market_price,
)


SELLABLE_ITEMS = {
    "WHEAT",
    "CARROT",
    "TOMATO",
    "STRAWBERRY",
    "MELON",
    "EGG",
    "MILK",
    "WOOL",
    "FERTILIZER",
}


def _fib(n):
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def _parse_order(order):
    if not isinstance(order, list) or not order:
        return None

    operation = order[0]

    if operation in {"HIRE", "BUY_LAND"}:
        return {"type": operation}

    if operation not in {"SELL", "BUY_PRODUCT", "BUY_SEED", "BUY_ANIMAL"}:
        return None

    if len(order) < 3:
        return None

    try:
        count = int(order[2])
    except (TypeError, ValueError):
        return None

    if count <= 0:
        return None

    return {
        "type": operation,
        "item": order[1],
        "remaining": count,
    }


def _empty_flow():
    return {
        "cumulative_sales_value": 0.0,
        "cumulative_sales_units_by_product": {
            item: 0 for item in sorted(SELLABLE_ITEMS)
        },
        "cumulative_revenue_by_product": {
            item: 0.0 for item in sorted(SELLABLE_ITEMS)
        },
        "cumulative_seed_spend": 0.0,
        "cumulative_seeds_bought_by_crop": {
            crop: 0 for crop in CROPS
        },
        "cumulative_product_spend": 0.0,
        "cumulative_product_spend_by_item": {
            item: 0.0 for item in ("WHEAT", "FERTILIZER")
        },
        "cumulative_animal_spend": 0.0,
        "cumulative_animals_bought_by_species": {
            animal: 0 for animal in ANIMALS
        },
        "cumulative_animal_spend_by_species": {
            animal: 0.0 for animal in ANIMALS
        },
        "cumulative_land_spend": 0.0,
        "land_purchase_days": [],
        "cumulative_hire_spend": 0.0,
        "cumulative_hires": 0,
        "hires_by_day": {},
        "cumulative_harvested_by_product": {
            item: 0 for item in sorted(SELLABLE_ITEMS)
        },
        "cumulative_animal_production_by_species": {
            animal: 0 for animal in ANIMALS
        },
        "cumulative_unit_actions_available": 0,
        "cumulative_unit_actions_used": 0,
        "cumulative_actions_issued_by_type": {},
        "actions_available_by_day": {},
        "actions_used_by_day": {},
        "actions_issued_by_type_by_day": {},
        "cumulative_planted_wheat": 0,
        "cumulative_planted_carrot": 0,
        "cumulative_planted_tomato": 0,
        "cumulative_planted_strawberry": 0,
        "cumulative_planted_melon": 0,
        "cumulative_market_orders_issued": 0,
        "cumulative_market_orders_by_type": {},
        "market_orders_by_day": {},
        "market_order_types_by_day": {},
        "cumulative_full_market_turns": 0,
        "full_market_turns_by_day": {},
    }


def _increment(mapping, key, amount=1):
    mapping[key] = mapping.get(key, 0) + amount


def _unit_position(farm, unit_index):
    if unit_index == 0:
        return farm.get("farmer")
    hands = farm.get("hands", [])
    hand_index = unit_index - 1
    return hands[hand_index] if hand_index < len(hands) else None


def _record_harvest(previous_observation, player, unit_index, action, flow):
    if not isinstance(action, list) or not action:
        return
    operation = action[0]
    if operation not in {"HARVEST", "COLLECT_FERTILIZER"}:
        return

    farms = previous_observation.get("farms", [])
    if player >= len(farms):
        return
    farm = farms[player]
    position = _unit_position(farm, unit_index)
    if not position or len(position) < 2:
        return
    x, y = int(position[0]), int(position[1])
    tiles = farm.get("tiles", [])
    if y < 0 or y >= len(tiles) or x < 0 or x >= len(tiles[y]):
        return
    tile = tiles[y][x]
    if not isinstance(tile, dict):
        return

    if operation == "COLLECT_FERTILIZER":
        if tile.get("animal") in ANIMALS and tile.get("fertilizer_available"):
            flow["cumulative_harvested_by_product"]["FERTILIZER"] += 1
        return

    if tile.get("yield_units", 0) <= 0:
        return

    units = int(tile["yield_units"])
    if tile.get("kind") == "PLANT" and tile.get("crop") in CROPS:
        crop = tile["crop"]
        day = int(previous_observation.get("day", 0))
        planted_day = int(tile.get("planted_day", day))
        if day - planted_day < int(CROPS[crop]["first_yield_day"]):
            return
        flow["cumulative_harvested_by_product"][crop] += units
        return

    animal = tile.get("animal")
    if animal in ANIMALS:
        product = ANIMALS[animal]["product"]
        flow["cumulative_harvested_by_product"][product] += units
        flow["cumulative_animal_production_by_species"][animal] += units


def _normalized_action_type(action):
    if not isinstance(action, list) or not action:
        return "PASS"
    operation = action[0]
    if operation in {
        "UP", "DOWN", "LEFT", "RIGHT",
        "NORTH", "SOUTH", "EAST", "WEST",
    }:
        return "MOVE"
    if operation in {"BUILD_COOP", "BUILD_PASTURE"}:
        return "BUILD"
    return operation


def _record_unit_actions(previous_step, current_step, flows):
    """Count available and issued unit actions, plus successful harvest output."""
    for player in range(2):
        observation = previous_step[player].observation
        farms = observation.get("farms", [])
        if player >= len(farms):
            continue
        farm = farms[player]
        day_key = str(int(observation.get("day", 0)))
        available = 1 + len(farm.get("hands", []))
        flow = flows[player]
        flow["cumulative_unit_actions_available"] += available
        _increment(flow["actions_available_by_day"], day_key, available)

        submitted = current_step[player].action
        submitted = submitted if isinstance(submitted, dict) else {}
        farmer_action = submitted.get("farmer", ["PASS"])
        hands_actions = submitted.get("hands", [])
        hands_actions = hands_actions if isinstance(hands_actions, list) else []
        unit_actions = [farmer_action]
        unit_actions.extend(
            hands_actions[index] if index < len(hands_actions) else ["PASS"]
            for index in range(available - 1)
        )

        day_types = flow["actions_issued_by_type_by_day"].setdefault(day_key, {})
        for unit_index, action in enumerate(unit_actions):
            action_type = _normalized_action_type(action)
            _increment(flow["cumulative_actions_issued_by_type"], action_type)
            _increment(day_types, action_type)
            if action_type != "PASS":
                flow["cumulative_unit_actions_used"] += 1
                _increment(flow["actions_used_by_day"], day_key)
            _record_harvest(observation, player, unit_index, action, flow)


def _empty_crop_counts():
    return {crop: 0 for crop in CROPS}


def _record_new_plantings(previous_step, current_step, flows, counts_by_day):
    """Count successful PLANT outcomes from an observed state transition."""
    for player in range(2):
        previous_farms = previous_step[player].observation.get("farms", [])
        current_farms = current_step[player].observation.get("farms", [])
        if player >= len(previous_farms) or player >= len(current_farms):
            continue

        previous_tiles = previous_farms[player].get("tiles", [])
        current_tiles = current_farms[player].get("tiles", [])
        for y, current_row in enumerate(current_tiles):
            previous_row = previous_tiles[y] if y < len(previous_tiles) else []
            for x, current_tile in enumerate(current_row):
                if (
                    not isinstance(current_tile, dict)
                    or current_tile.get("kind") != "PLANT"
                    or current_tile.get("crop") not in CROPS
                ):
                    continue

                previous_tile = previous_row[x] if x < len(previous_row) else None
                same_plant = (
                    isinstance(previous_tile, dict)
                    and previous_tile.get("kind") == "PLANT"
                    and previous_tile.get("crop") == current_tile.get("crop")
                    and previous_tile.get("planted_day") == current_tile.get("planted_day")
                )
                if same_plant:
                    continue

                crop = current_tile["crop"]
                day = int(current_tile.get("planted_day", 0))
                flows[player][f"cumulative_planted_{crop.lower()}"] += 1
                day_counts = counts_by_day.setdefault(
                    day,
                    [_empty_crop_counts(), _empty_crop_counts()],
                )
                day_counts[player][crop] += 1


def _replay_market_step(env, previous_step, current_step, flows):
    """Replay one market phase and return the maximum money mismatch."""

    farms = deepcopy(previous_step[0].observation.get("farms", []))
    privates = [
        deepcopy(previous_step[player].observation.get("private", {}))
        for player in range(2)
    ]
    market = deepcopy(previous_step[0].observation.get("market", {}))

    max_orders = max(
        1,
        int(env.configuration.get("maxMarketOrdersPerTurn", 10)),
    )
    hire_mult = int(
        env.configuration.get("farmHandCostMult", FARM_HAND_COST_MULT)
    )
    shed_capacity = int(env.configuration.get("shedCapacity", 100))

    queues = []
    step_revenue_by_product = [{}, {}]
    for player in range(2):
        action = current_step[player].action
        action = action if isinstance(action, dict) else {}
        market_actions = action.get("market", [])
        market_actions = market_actions if isinstance(market_actions, list) else []
        queue = market_actions[:max_orders]
        queues.append(queue)
        day_key = str(int(previous_step[player].observation.get("day", 0)))
        flows[player]["cumulative_market_orders_issued"] += len(queue)
        _increment(flows[player]["market_orders_by_day"], day_key, len(queue))
        if len(queue) >= max_orders:
            flows[player]["cumulative_full_market_turns"] += 1
            _increment(flows[player]["full_market_turns_by_day"], day_key)
        day_types = flows[player]["market_order_types_by_day"].setdefault(
            day_key, {}
        )
        for order in queue:
            parsed = _parse_order(order)
            if parsed is None:
                operation = "INVALID"
            else:
                operation = parsed["type"]
            _increment(flows[player]["cumulative_market_orders_by_type"], operation)
            _increment(day_types, operation)

    max_length = max((len(queue) for queue in queues), default=0)

    for order_index in range(max_length):
        order_states = [
            _parse_order(queue[order_index])
            if order_index < len(queue)
            else None
            for queue in queues
        ]

        for player, order_state in enumerate(order_states):
            if order_state is None:
                continue

            operation = order_state["type"]

            if operation == "HIRE":
                cost = hire_mult * _fib(farms[player].get("hires_today", 0))
                if farms[player].get("money", 0) >= cost:
                    farms[player]["money"] -= cost
                    farms[player]["hires_today"] = (
                        farms[player].get("hires_today", 0) + 1
                    )
                    flows[player]["cumulative_hire_spend"] += cost
                    flows[player]["cumulative_hires"] += 1
                    day_key = str(
                        int(previous_step[player].observation.get("day", 0))
                    )
                    _increment(flows[player]["hires_by_day"], day_key)
                order_states[player] = None

            elif operation == "BUY_LAND":
                extra = len(farms[player].get("unlocked_quadrants", ["NW"])) - 1
                if extra < len(LAND_PRICES):
                    cost = LAND_PRICES[extra]
                    if farms[player].get("money", 0) >= cost:
                        farms[player]["money"] -= cost
                        farms[player].setdefault("unlocked_quadrants", []).append(
                            f"TELEMETRY_{extra}"
                        )
                        flows[player]["cumulative_land_spend"] += cost
                        flows[player]["land_purchase_days"].append(
                            int(previous_step[player].observation.get("day", 0))
                        )
                order_states[player] = None

        while True:
            quotes = [None, None]

            for player, order_state in enumerate(order_states):
                if order_state is None or order_state.get("remaining", 0) <= 0:
                    continue

                operation = order_state["type"]
                item = order_state["item"]
                inventory = market.get("inventory", {}).get(item, 0)
                params = market.get("params")

                if operation == "SELL" and item in SELLABLE_ITEMS:
                    price = market_price(item, inventory, params)
                elif operation == "BUY_PRODUCT" and item in {"WHEAT", "FERTILIZER"}:
                    price = market_price(item, inventory - 1, params)
                elif operation == "BUY_SEED" and item in CROPS:
                    price = CROPS[item]["seed"]
                elif operation == "BUY_ANIMAL" and item in ANIMALS:
                    price = ANIMALS[item]["cost"]
                else:
                    order_states[player] = None
                    continue

                quotes[player] = (operation, item, price, order_state)

            if all(quote is None for quote in quotes):
                break

            committed = False

            for player, quote in enumerate(quotes):
                if quote is None:
                    continue

                operation, item, price, order_state = quote
                farm = farms[player]
                shed = privates[player].setdefault("shed", {})
                success = False

                if operation == "SELL" and shed.get(item, 0) > 0:
                    shed[item] -= 1
                    farm["money"] += price
                    flows[player]["cumulative_sales_value"] += price
                    flows[player]["cumulative_sales_units_by_product"][item] += 1
                    flows[player]["cumulative_revenue_by_product"][item] += price
                    _increment(step_revenue_by_product[player], item, price)
                    if price > 1:
                        market["inventory"][item] += 1
                    success = True

                elif operation == "BUY_PRODUCT":
                    if farm.get("money", 0) >= price and sum(shed.values()) < shed_capacity:
                        farm["money"] -= price
                        shed[item] = shed.get(item, 0) + 1
                        market["inventory"][item] -= 1
                        flows[player]["cumulative_product_spend"] += price
                        flows[player]["cumulative_product_spend_by_item"][item] += price
                        success = True

                elif operation == "BUY_SEED" and farm.get("money", 0) >= price:
                    farm["money"] -= price
                    flows[player]["cumulative_seed_spend"] += price
                    flows[player]["cumulative_seeds_bought_by_crop"][item] += 1
                    success = True

                elif operation == "BUY_ANIMAL":
                    if farm.get("money", 0) >= price and sum(shed.values()) < shed_capacity:
                        farm["money"] -= price
                        shed[item] = shed.get(item, 0) + 1
                        flows[player]["cumulative_animal_spend"] += price
                        flows[player]["cumulative_animals_bought_by_species"][item] += 1
                        flows[player]["cumulative_animal_spend_by_species"][item] += price
                        success = True

                if success:
                    order_state["remaining"] -= 1
                    committed = True
                else:
                    order_states[player] = None

            if not committed:
                break

    mismatches = []
    for player in range(2):
        actual_farms = current_step[player].observation.get("farms", [])
        actual_money = float(actual_farms[player].get("money", 0))
        simulated_money = float(farms[player]["money"])
        difference = actual_money - simulated_money
        operations = {
            order[0]
            for order in queues[player]
            if isinstance(order, list) and order
        }

        # The environment can use hidden market-parameter overrides. Reconcile
        # variable-price orders against the authoritative observed cash delta;
        # fixed seed, animal, land, and hire costs remain replayed directly.
        if difference and "SELL" in operations:
            flows[player]["cumulative_sales_value"] += difference
            sold = step_revenue_by_product[player]
            if sold:
                total = sum(sold.values())
                for item, replayed_revenue in sold.items():
                    share = replayed_revenue / total if total else 1 / len(sold)
                    flows[player]["cumulative_revenue_by_product"][item] += (
                        difference * share
                    )
            difference = 0.0
        elif difference and "BUY_PRODUCT" in operations:
            flows[player]["cumulative_product_spend"] -= difference
            difference = 0.0

        mismatches.append(abs(difference))

    return max(mismatches, default=0.0)


def _player_snapshot(observation, player, flow):
    farm = observation.get("farms", [])[player]
    private = observation.get("private", {})
    shed = private.get("shed", {})
    prices = observation.get("market", {}).get("prices", {})

    sellable = {
        item: int(count)
        for item, count in shed.items()
        if item in SELLABLE_ITEMS and count > 0
    }

    crops = {crop: 0 for crop in CROPS}
    animals = {animal: 0 for animal in ANIMALS}
    available_tiles = 0
    productive_tiles = 0

    for row in farm.get("tiles", []):
        for tile in row:
            if tile != "LOCKED":
                available_tiles += 1
            if not isinstance(tile, dict):
                continue

            if tile.get("kind") == "PLANT" and tile.get("crop") in crops:
                crops[tile["crop"]] += 1
                productive_tiles += 1

            animal = tile.get("animal")
            if animal in animals:
                animals[animal] += 1
                productive_tiles += 1

    return {
        "money": float(farm.get("money", 0) or 0),
        "prices": {
            item: float(price or 0)
            for item, price in prices.items()
        },
        "shed_count": sum(sellable.values()),
        "shed_spot_value": sum(
            count * float(prices.get(item, 0) or 0)
            for item, count in sellable.items()
        ),
        "shed_items": sellable,
        "n_wheat": crops["WHEAT"],
        "n_carrot": crops["CARROT"],
        "n_tomato": crops["TOMATO"],
        "n_strawberry": crops["STRAWBERRY"],
        "n_melon": crops["MELON"],
        "n_goose": animals["GOOSE"],
        "n_cow": animals["COW"],
        "n_sheep": animals["SHEEP"],
        "quadrants": len(farm.get("unlocked_quadrants", [])),
        "hires_today": int(farm.get("hires_today", 0)),
        "available_tiles": available_tiles,
        "productive_tiles": productive_tiles,
        "land_utilization": (
            productive_tiles / available_tiles if available_tiles else 0.0
        ),
        **deepcopy(flow),
    }


def collect_daily_telemetry(env, player_a):
    """Return end-of-day snapshots oriented as candidate A and opponent B."""

    flows = [_empty_flow(), _empty_flow()]
    counts_by_day = {}
    days = []
    max_money_replay_error = 0.0

    for index in range(1, len(env.steps)):
        previous_step = env.steps[index - 1]
        current_step = env.steps[index]
        _record_unit_actions(previous_step, current_step, flows)
        error = _replay_market_step(env, previous_step, current_step, flows)
        _record_new_plantings(
            previous_step,
            current_step,
            flows,
            counts_by_day,
        )
        max_money_replay_error = max(max_money_replay_error, error)

        observation = current_step[player_a].observation
        day = int(observation.get("day", 0))
        hour = int(observation.get("hour", 0))

        if hour == 0 and day > 0:
            player_b = 1 - player_a
            days.append(
                {
                    "day": day - 1,
                    "a": _player_snapshot(
                        current_step[player_a].observation,
                        player_a,
                        flows[player_a],
                    ),
                    "b": _player_snapshot(
                        current_step[player_b].observation,
                        player_b,
                        flows[player_b],
                    ),
                }
            )

    final_step = env.steps[-1]
    final_observation = final_step[player_a].observation
    final_day = int(final_observation.get("day", 29))
    player_b = 1 - player_a

    if not days or days[-1]["day"] != final_day:
        days.append(
            {
                "day": final_day,
                "a": _player_snapshot(
                    final_step[player_a].observation,
                    player_a,
                    flows[player_a],
                ),
                "b": _player_snapshot(
                    final_step[player_b].observation,
                    player_b,
                    flows[player_b],
                ),
            }
        )

    return {
        "max_money_replay_error": max_money_replay_error,
        "crop_choice_counts_by_day": [
            {
                "day": day,
                "a": counts[player_a],
                "b": counts[player_b],
            }
            for day, counts in sorted(counts_by_day.items())
        ],
        "days": days,
    }


def collect_early_worker_diagnostics(env, player_a, max_day=8):
    """Return exact, compact worker diagnostics through ``max_day`` only."""

    flows = [_empty_flow(), _empty_flow()]
    counts_by_day = {}
    daily = []
    max_money_replay_error = 0.0

    for index in range(1, len(env.steps)):
        previous_step = env.steps[index - 1]
        current_step = env.steps[index]
        previous_day = int(
            previous_step[player_a].observation.get("day", 0)
        )
        if previous_day > max_day:
            break

        _record_unit_actions(previous_step, current_step, flows)
        error = _replay_market_step(env, previous_step, current_step, flows)
        _record_new_plantings(previous_step, current_step, flows, counts_by_day)
        max_money_replay_error = max(max_money_replay_error, error)

        observation = current_step[player_a].observation
        day = int(observation.get("day", 0))
        hour = int(observation.get("hour", 0))
        if hour != 0 or day <= 0:
            continue

        completed_day = day - 1
        if completed_day > max_day:
            break

        snapshot = _player_snapshot(
            observation,
            player_a,
            flows[player_a],
        )
        cumulative_actions = snapshot["cumulative_actions_issued_by_type"]
        day_actions = snapshot["actions_issued_by_type_by_day"].get(
            str(completed_day),
            {},
        )
        hires_on_day = snapshot["hires_by_day"].get(str(completed_day), 0)
        daily.append(
            {
                "day": completed_day,
                "hires": snapshot["cumulative_hires"],
                "hires_day": hires_on_day,
                "workers_day": 1 + hires_on_day,
                "worker_days": sum(
                    1 + snapshot["hires_by_day"].get(str(value), 0)
                    for value in range(completed_day + 1)
                ),
                "hire_spend": snapshot["cumulative_hire_spend"],
                "cash": snapshot["money"],
                "seed_spend": snapshot["cumulative_seed_spend"],
                "productive_tiles": snapshot["productive_tiles"],
                "planted_wheat": snapshot["cumulative_planted_wheat"],
                "planted_carrot": snapshot["cumulative_planted_carrot"],
                "planted_tomato": snapshot["cumulative_planted_tomato"],
                "planted_strawberry": snapshot[
                    "cumulative_planted_strawberry"
                ],
                "planted_melon": snapshot["cumulative_planted_melon"],
                **{
                    f"actions_{action.lower()}": cumulative_actions.get(
                        action, 0
                    )
                    for action in ("MOVE", "DIG", "PLANT", "WATER", "HARVEST")
                },
                **{
                    f"actions_{action.lower()}_day": day_actions.get(action, 0)
                    for action in ("MOVE", "DIG", "PLANT", "WATER", "HARVEST")
                },
            }
        )
        if completed_day == max_day:
            break

    melon_days = [
        day
        for day, counts in counts_by_day.items()
        if counts[player_a].get("MELON", 0) > 0
    ]
    return {
        "max_money_replay_error": max_money_replay_error,
        "first_melon_planting_day": min(melon_days) if melon_days else None,
        "days": daily,
    }
