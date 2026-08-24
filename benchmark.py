import argparse
import csv
import importlib
import json
import os
import statistics
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from simulation import Simulator
from agent import agent


BASE_RESULT_FIELDS = [
    "seed",
    "seat_a",
    "reward_a",
    "reward_b",
    "margin",
    "result",
    "status_a",
    "status_b",
    "final_money_a",
    "final_money_b",
    "final_shed_count_a",
    "final_shed_count_b",
    "final_shed_spot_value_a",
    "final_shed_spot_value_b",
    "final_shed_items_a",
    "final_shed_items_b",
]

LAND_DIAGNOSTIC_FIELDS = [
    "first_expansion_day_a",
    "productive_tiles_before_first_expansion_a",
    "cash_before_first_expansion_a",
    "cash_after_first_expansion_a",
    "third_expansion_day_b",
    "peak_productive_tiles_a",
    "move_actions_a",
    "move_actions_b",
]

WORKER_DIAGNOSTIC_FIELDS = ["early_worker_diagnostics_json"]


# ============================================================
# UTILIDADES
# ============================================================

def percentile(values, p):
    """
    Percentil simple con interpolacion lineal.

    p:
        0.10 -> P10
        0.50 -> P50
        0.90 -> P90
    """

    if not values:
        return 0.0

    values = sorted(values)

    if len(values) == 1:
        return values[0]

    index = (len(values) - 1) * p

    lower = int(index)
    upper = min(lower + 1, len(values) - 1)

    weight = index - lower

    return (
        values[lower] * (1.0 - weight)
        + values[upper] * weight
    )


def classify(margin):
    if margin > 0:
        return "WIN"

    if margin < 0:
        return "LOSS"

    return "DRAW"


def final_player_metrics(env, player):
    """Extrae dinero e inventario vendible del ultimo estado."""

    observation = env.steps[-1][player].observation
    farms = observation.get("farms", [])
    farm = farms[player] if player < len(farms) else {}
    private = observation.get("private", {})
    market = observation.get("market", {})

    shed = private.get("shed", {})
    prices = market.get("prices", {})
    animals = {"GOOSE", "COW", "SHEEP"}
    unsold_items = {
        item: int(count)
        for item, count in shed.items()
        if item not in animals and count > 0
    }

    return {
        "money": float(farm.get("money", 0) or 0),
        "shed_count": sum(unsold_items.values()),
        "shed_spot_value": sum(
            count * float(prices.get(item, 0) or 0)
            for item, count in unsold_items.items()
        ),
        "shed_items": json.dumps(
            unsold_items,
            sort_keys=True,
            separators=(",", ":"),
        ),
    }


def cheap_land_diagnostics(env, player_a):
    """Extract land and movement diagnostics without full telemetry replay."""

    player_b = 1 - player_a
    move_operations = {
        "UP", "DOWN", "LEFT", "RIGHT",
        "NORTH", "SOUTH", "EAST", "WEST",
    }
    moves = [0, 0]
    peak_productive_a = 0
    first_expansion_day_a = None
    productive_before_first_a = None
    cash_before_first_a = None
    cash_after_first_a = None
    third_expansion_day_b = None

    def productive_tiles(farm):
        productive = 0
        for row in farm.get("tiles", []):
            for tile in row:
                if not isinstance(tile, dict):
                    continue
                if tile.get("kind") == "PLANT" or tile.get("animal"):
                    productive += 1
        return productive

    for index, step in enumerate(env.steps):
        observation_a = step[player_a].observation
        farms_a = observation_a.get("farms", [])
        if player_a < len(farms_a):
            farm_a = farms_a[player_a]
            productive = productive_tiles(farm_a)
            peak_productive_a = max(peak_productive_a, productive)

            if index > 0 and first_expansion_day_a is None:
                previous_observation_a = env.steps[index - 1][player_a].observation
                previous_farms_a = previous_observation_a.get("farms", [])
                if player_a < len(previous_farms_a):
                    previous_farm_a = previous_farms_a[player_a]
                    previous_quadrants = len(
                        previous_farm_a.get("unlocked_quadrants", [])
                    )
                    current_quadrants = len(
                        farm_a.get("unlocked_quadrants", [])
                    )
                    if previous_quadrants == 1 and current_quadrants >= 2:
                        first_expansion_day_a = int(observation_a.get("day", 0))
                        productive_before_first_a = productive_tiles(previous_farm_a)
                        cash_before_first_a = float(
                            previous_farm_a.get("money", 0) or 0
                        )
                        cash_after_first_a = float(farm_a.get("money", 0) or 0)

        if third_expansion_day_b is None:
            observation_b = step[player_b].observation
            farms_b = observation_b.get("farms", [])
            if player_b < len(farms_b):
                quadrants = len(farms_b[player_b].get("unlocked_quadrants", []))
                if quadrants >= 3:
                    third_expansion_day_b = int(observation_b.get("day", 0))

        if index == 0:
            continue
        for player in range(2):
            submitted = step[player].action
            submitted = submitted if isinstance(submitted, dict) else {}
            unit_actions = [submitted.get("farmer", ["PASS"])]
            hands = submitted.get("hands", [])
            if isinstance(hands, list):
                unit_actions.extend(hands)
            moves[player] += sum(
                1
                for action in unit_actions
                if isinstance(action, list)
                and action
                and action[0] in move_operations
            )

    return {
        "first_expansion_day_a": first_expansion_day_a,
        "productive_tiles_before_first_expansion_a": productive_before_first_a,
        "cash_before_first_expansion_a": cash_before_first_a,
        "cash_after_first_expansion_a": cash_after_first_a,
        "third_expansion_day_b": third_expansion_day_b,
        "peak_productive_tiles_a": peak_productive_a,
        "move_actions_a": moves[player_a],
        "move_actions_b": moves[player_b],
    }


# ============================================================
# EJECUTAR UNA PARTIDA
# ============================================================

def run_game(
    simulator,
    agent_a,
    agent_b,
    seed,
    a_is_player0,
    collect_telemetry=False,
    collect_land_diagnostics=False,
    collect_worker_diagnostics=False,
    worker_diagnostics_max_day=8,
):
    """
    Ejecuta una partida.

    Siempre devuelve los resultados desde
    el punto de vista de agent_a.
    """

    if a_is_player0:

        env = simulator.run(
            agent_a,
            agent_b,
            seed=seed,
        )

        results = simulator.result(env)

        reward_a = results[0]["reward"]
        reward_b = results[1]["reward"]

        status_a = results[0]["status"]
        status_b = results[1]["status"]

        seat = 0

    else:

        env = simulator.run(
            agent_b,
            agent_a,
            seed=seed,
        )

        results = simulator.result(env)

        reward_a = results[1]["reward"]
        reward_b = results[0]["reward"]

        status_a = results[1]["status"]
        status_b = results[0]["status"]

        seat = 1

    reward_a = float(reward_a or 0)
    reward_b = float(reward_b or 0)

    margin = reward_a - reward_b
    final_a = final_player_metrics(env, seat)
    final_b = final_player_metrics(env, 1 - seat)

    row = {
        "seed": seed,
        "seat_a": seat,
        "reward_a": reward_a,
        "reward_b": reward_b,
        "margin": margin,
        "result": classify(margin),
        "status_a": status_a,
        "status_b": status_b,
        "final_money_a": final_a["money"],
        "final_money_b": final_b["money"],
        "final_shed_count_a": final_a["shed_count"],
        "final_shed_count_b": final_b["shed_count"],
        "final_shed_spot_value_a": final_a["shed_spot_value"],
        "final_shed_spot_value_b": final_b["shed_spot_value"],
        "final_shed_items_a": final_a["shed_items"],
        "final_shed_items_b": final_b["shed_items"],
    }

    if collect_telemetry:
        from telemetry import collect_daily_telemetry

        row["_telemetry"] = collect_daily_telemetry(env, seat)

    if collect_land_diagnostics:
        row.update(cheap_land_diagnostics(env, seat))

    if collect_worker_diagnostics:
        from telemetry import collect_early_worker_diagnostics

        row["early_worker_diagnostics_json"] = json.dumps(
            collect_early_worker_diagnostics(
                env,
                seat,
                max_day=worker_diagnostics_max_day,
            ),
            separators=(",", ":"),
        )

    return row


# ============================================================
# EJECUTAR UNA SEED (2 PARTIDAS)
# ============================================================

def run_seed(
    seed,
    agent_a,
    agent_b="starter",
    collect_telemetry=False,
    time_exponent=2.10,
    melon_score_weight=1.0,
    animal_feed_wheat_score_weight=1.60,
    early_hire_floor=1,
    melon_phase_hire_floor=7,
    animal_phase_hire_floor=8,
    animal_phase_hire_min_day=15,
    animal_phase_hire_max_day=27,
    cow_shock_hire_floor=1,
    first_expansion_min_day=0,
    first_expansion_min_productive_tiles=26,
    first_expansion_min_days_left=15,
    first_expansion_reserve_cash=500.0,

    enable_goose_branch=False,
    enable_third_quadrant=False,
    max_cows=16,
    max_sheep=0,
    early_cow_capacity=8,
    cow_full_capacity_day=12,
    cow_branch_min_day=6,
    cow_min_days_left_to_buy=9,
    cow_entry_priority=1050,
    animal_feed_wheat_buffer=2,
    animal_feed_purchase_interval_hours=12,
    animal_feed_purchase_hour_offset=0,
    animal_feed_purchase_min_days_left=7,
    animal_wheat_sell_reserve_per_animal=2,
    prefer_near_shed_pastures=False,
    early_pasture_reserved_tiles=0,
    pickup_wheat_priority=600,
    care_priority=700,
    forced_wheat_purchase_last_day=-1,
    opening_seed_target_per_worker=3,
    task_distance_penalty=50,
    task_on_target_bonus=150,
    global_greedy_assignment=True,
    optimal_global_assignment=False,
    reoptimize_selected_task_workers=False,
    planned_sale_budget_fraction=0.0,
    sell_interval_hours=1,
    sell_min_shed_total=10,
    sell_max_units_per_item=50,
    fertilizer_sell_reserve=0,
    fertilizer_collection_priority=500,
    animal_harvest_priority=650,
    enable_fertilizer_application=False,
    enable_fertilizer_collection=True,
    collect_land_diagnostics=False,
    collect_worker_diagnostics=False,
    worker_diagnostics_max_day=8,
):
    """Ejecuta ambos asientos de una seed en el mismo proceso."""

    # Windows starts fresh worker interpreters. Configure the candidate's
    # modular Economy explicitly in every process instead of relying on an
    # inherited global value. Frozen baselines are self-contained modules and
    # are therefore unaffected.
    import economy
    import planner

    economy.TIME_EXPONENT = float(time_exponent)
    economy.MELON_SCORE_WEIGHT = float(melon_score_weight)
    economy.ANIMAL_FEED_WHEAT_SCORE_WEIGHT = float(
        animal_feed_wheat_score_weight
    )
    planner.EARLY_HIRE_FLOOR = int(early_hire_floor)
    planner.MELON_PHASE_HIRE_FLOOR = int(melon_phase_hire_floor)
    planner.ANIMAL_PHASE_HIRE_FLOOR = int(animal_phase_hire_floor)
    planner.ANIMAL_PHASE_HIRE_MIN_DAY = int(animal_phase_hire_min_day)
    planner.ANIMAL_PHASE_HIRE_MAX_DAY = int(animal_phase_hire_max_day)
    planner.COW_SHOCK_HIRE_FLOOR = int(cow_shock_hire_floor)
    planner.FIRST_EXPANSION_MIN_DAY = int(first_expansion_min_day)

    planner.FIRST_EXPANSION_MIN_DAYS_LEFT = int(first_expansion_min_days_left)
    planner.FIRST_EXPANSION_RESERVE_CASH = float(first_expansion_reserve_cash)
    planner.FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = int(
        first_expansion_min_productive_tiles
    )
    planner.ENABLE_GOOSE_BRANCH = bool(enable_goose_branch)
    planner.ENABLE_THIRD_QUADRANT = bool(enable_third_quadrant)
    planner.MAX_COWS = int(max_cows)
    planner.MAX_SHEEP = int(max_sheep)
    planner.EARLY_COW_CAPACITY = int(early_cow_capacity)
    planner.COW_FULL_CAPACITY_DAY = int(cow_full_capacity_day)
    planner.MAX_SHEEP = int(max_sheep)
    planner.COW_BRANCH_MIN_DAY = int(cow_branch_min_day)
    planner.COW_MIN_DAYS_LEFT_TO_BUY = int(cow_min_days_left_to_buy)
    planner.P_COW_ENTRY = int(cow_entry_priority)
    planner.ANIMAL_FEED_WHEAT_BUFFER = int(animal_feed_wheat_buffer)
    planner.ANIMAL_FEED_PURCHASE_INTERVAL_HOURS = int(
        animal_feed_purchase_interval_hours
    )
    planner.ANIMAL_FEED_PURCHASE_HOUR_OFFSET = int(
        animal_feed_purchase_hour_offset
    )
    planner.ANIMAL_FEED_PURCHASE_MIN_DAYS_LEFT = int(
        animal_feed_purchase_min_days_left
    )
    planner.ANIMAL_WHEAT_SELL_RESERVE_PER_ANIMAL = int(
        animal_wheat_sell_reserve_per_animal
    )
    planner.PREFER_NEAR_SHED_PASTURES = bool(prefer_near_shed_pastures)
    planner.EARLY_PASTURE_RESERVED_TILES = int(early_pasture_reserved_tiles)
    planner.P_PICKUP_WHEAT = int(pickup_wheat_priority)
    planner.P_CARE = int(care_priority)
    planner.FORCED_WHEAT_PURCHASE_LAST_DAY = int(
        forced_wheat_purchase_last_day
    )
    planner.OPENING_SEED_TARGET_PER_WORKER = int(
        opening_seed_target_per_worker
    )
    planner.TASK_DISTANCE_PENALTY = int(task_distance_penalty)
    planner.TASK_ON_TARGET_BONUS = int(task_on_target_bonus)
    planner.GLOBAL_GREEDY_ASSIGNMENT = bool(global_greedy_assignment)
    planner.OPTIMAL_GLOBAL_ASSIGNMENT = bool(optimal_global_assignment)
    planner.REOPTIMIZE_SELECTED_TASK_WORKERS = bool(
        reoptimize_selected_task_workers
    )
    planner.PLANNED_SALE_BUDGET_FRACTION = float(
        planned_sale_budget_fraction
    )
    planner.SELL_INTERVAL_HOURS = int(sell_interval_hours)
    planner.SELL_MIN_SHED_TOTAL = int(sell_min_shed_total)
    planner.SELL_MAX_UNITS_PER_ITEM = int(sell_max_units_per_item)
    planner.FERTILIZER_SELL_RESERVE = int(fertilizer_sell_reserve)
    planner.P_COLLECT_FERT = int(fertilizer_collection_priority)
    planner.P_ANIMAL_HARVEST = int(animal_harvest_priority)
    planner.ENABLE_FERTILIZER_APPLICATION = bool(enable_fertilizer_application)
    planner.ENABLE_FERTILIZER_COLLECTION = bool(enable_fertilizer_collection)

    simulator = Simulator(debug=False)

    return [
        run_game(
            simulator,
            agent_a,
            agent_b,
            seed,
            a_is_player0=True,
            collect_telemetry=collect_telemetry,
            collect_land_diagnostics=collect_land_diagnostics,
            collect_worker_diagnostics=collect_worker_diagnostics,
            worker_diagnostics_max_day=worker_diagnostics_max_day,
        ),
        run_game(
            simulator,
            agent_a,
            agent_b,
            seed,
            a_is_player0=False,
            collect_telemetry=collect_telemetry,
            collect_land_diagnostics=collect_land_diagnostics,
            collect_worker_diagnostics=collect_worker_diagnostics,
            worker_diagnostics_max_day=worker_diagnostics_max_day,
        ),
    ]


def resolve_opponent(opponent):
    """Convierte el nombre de una baseline congelada en su agente."""

    if opponent in {
        "baseline_v0",
        "baseline_v1",
        "baseline_v2",
        "baseline_v3",
        "baseline_v4",
        "baseline_v5",
        "baseline_v6",
        "baseline_v7",
        "baseline_v8",
        "baseline_v9",
        "baseline_v10",
        "baseline_v11",
        "baseline_v12",
        "baseline_v13",
        "baseline_v14",
        "baseline_v15",
        "baseline_v16",
        "baseline_v17",
        "baseline_v18",
        "baseline_v19",
        "baseline_v20",
        "baseline_v21",
        "baseline_v22",
        "baseline_v23",
        "baseline_v24",
        "baseline_v25",
        "baseline_v26",
        "baseline_v27",
        "baseline_v28",
        "baseline_v29",
        "baseline_v30",
        "baseline_v31",
        "baseline_v32",
    }:
        module = importlib.import_module(f"baselines.{opponent}")
        return module.agent

    return opponent


def resolve_candidate(candidate):
    """Resolve the modular agent or a frozen self-contained baseline."""
    if candidate == "modular":
        return agent
    if candidate in {
        "baseline_v0",
        "baseline_v1",
        "baseline_v2",
        "baseline_v3",
        "baseline_v4",
        "baseline_v5",
        "baseline_v6",
        "baseline_v7",
        "baseline_v8",
        "baseline_v9",
        "baseline_v10",
        "baseline_v11",
        "baseline_v12",
        "baseline_v13",
        "baseline_v14",
        "baseline_v15",
        "baseline_v16",
        "baseline_v17",
        "baseline_v18",
        "baseline_v19",
        "baseline_v20",
        "baseline_v21",
        "baseline_v22",
        "baseline_v23",
        "baseline_v24",
        "baseline_v25",
        "baseline_v26",
        "baseline_v27",
        "baseline_v28",
        "baseline_v29",
        "baseline_v30",
        "baseline_v31",
        "baseline_v32",
    }:
        module = importlib.import_module(f"baselines.{candidate}")
        return module.agent
    raise ValueError(f"Candidato desconocido: {candidate}")


def default_workers():
    """Usa tres cuartos de las CPU logicas disponibles."""

    logical_cpus = os.cpu_count() or 1
    return max(1, logical_cpus * 3 // 4)


# ============================================================
# BENCHMARK
# ============================================================

def benchmark(
    agent_a,
    agent_b="starter",
    num_seeds=100,
    save_csv=True,
    csv_filename="benchmark_results.csv",
    workers=None,
    telemetry_filename=None,
    seed_start=0,
    time_exponent=2.10,
    melon_score_weight=1.0,
    animal_feed_wheat_score_weight=1.60,
    early_hire_floor=1,
    melon_phase_hire_floor=7,
    animal_phase_hire_floor=8,
    animal_phase_hire_min_day=15,
    animal_phase_hire_max_day=27,
    cow_shock_hire_floor=1,
    first_expansion_min_day=0,
    first_expansion_min_productive_tiles=26,
    first_expansion_min_days_left=15,
    first_expansion_reserve_cash=500.0,
    enable_goose_branch=False,
    enable_third_quadrant=False,
    max_cows=16,
    max_sheep=0,
    early_cow_capacity=8,
    cow_full_capacity_day=12,
    cow_branch_min_day=6,
    cow_min_days_left_to_buy=9,
    cow_entry_priority=1050,
    animal_feed_wheat_buffer=2,
    animal_feed_purchase_interval_hours=12,
    animal_feed_purchase_hour_offset=0,
    animal_feed_purchase_min_days_left=7,
    animal_wheat_sell_reserve_per_animal=2,
    prefer_near_shed_pastures=False,
    early_pasture_reserved_tiles=0,
    pickup_wheat_priority=600,
    care_priority=700,
    forced_wheat_purchase_last_day=-1,
    opening_seed_target_per_worker=3,
    task_distance_penalty=50,
    task_on_target_bonus=150,
    global_greedy_assignment=True,
    optimal_global_assignment=False,
    reoptimize_selected_task_workers=False,
    planned_sale_budget_fraction=0.0,
    sell_interval_hours=1,
    sell_min_shed_total=10,
    sell_max_units_per_item=50,
    fertilizer_sell_reserve=0,
    fertilizer_collection_priority=500,
    animal_harvest_priority=650,
    enable_fertilizer_application=False,
    enable_fertilizer_collection=True,
    collect_land_diagnostics=False,
    collect_worker_diagnostics=False,
    worker_diagnostics_max_day=8,
):

    if num_seeds < 1:
        raise ValueError("num_seeds debe ser al menos 1")
    if seed_start < 0:
        raise ValueError("seed_start no puede ser negativo")
    if time_exponent <= 0:
        raise ValueError("time_exponent debe ser positivo")
    if melon_score_weight <= 0:
        raise ValueError("melon_score_weight debe ser positivo")
    if animal_feed_wheat_score_weight <= 0:
        raise ValueError("animal_feed_wheat_score_weight debe ser positivo")
    if early_hire_floor < 1:
        raise ValueError("early_hire_floor debe ser al menos 1")
    if melon_phase_hire_floor < 1:
        raise ValueError("melon_phase_hire_floor debe ser al menos 1")
    if animal_phase_hire_floor < 1:
        raise ValueError("animal_phase_hire_floor debe ser al menos 1")
    if animal_phase_hire_min_day < 0:
        raise ValueError("animal_phase_hire_min_day no puede ser negativo")
    if animal_phase_hire_max_day < animal_phase_hire_min_day:
        raise ValueError("animal_phase_hire_max_day no puede preceder al inicio")
    if cow_shock_hire_floor < 1:
        raise ValueError("cow_shock_hire_floor debe ser al menos 1")
    if max_cows < 0:
        raise ValueError("max_cows no puede ser negativo")
    if early_cow_capacity < 0:
        raise ValueError("early_cow_capacity no puede ser negativo")
    if cow_full_capacity_day < 0:
        raise ValueError("cow_full_capacity_day no puede ser negativo")
    if max_sheep < 0:
        raise ValueError("max_sheep no puede ser negativo")
    if cow_branch_min_day < 0:
        raise ValueError("cow_branch_min_day no puede ser negativo")
    if cow_min_days_left_to_buy < 1:
        raise ValueError("cow_min_days_left_to_buy debe ser positivo")
    if cow_entry_priority < 0:
        raise ValueError("cow_entry_priority no puede ser negativo")
    if animal_feed_wheat_buffer < 0:
        raise ValueError("animal_feed_wheat_buffer no puede ser negativo")
    if animal_feed_purchase_interval_hours < 1:
        raise ValueError(
            "animal_feed_purchase_interval_hours debe ser al menos 1"
        )
    if not 0 <= animal_feed_purchase_hour_offset < animal_feed_purchase_interval_hours:
        raise ValueError(
            "animal_feed_purchase_hour_offset debe estar en [0, intervalo)"
        )
    if animal_feed_purchase_min_days_left < 0:
        raise ValueError("animal_feed_purchase_min_days_left no puede ser negativo")
    if animal_wheat_sell_reserve_per_animal < 0:
        raise ValueError("animal_wheat_sell_reserve_per_animal no puede ser negativo")
    if early_pasture_reserved_tiles < 0:
        raise ValueError("early_pasture_reserved_tiles no puede ser negativo")
    if pickup_wheat_priority < 0:
        raise ValueError("pickup_wheat_priority no puede ser negativo")
    if care_priority < 0:
        raise ValueError("care_priority no puede ser negativo")
    if forced_wheat_purchase_last_day < -1:
        raise ValueError(
            "forced_wheat_purchase_last_day debe ser al menos -1"
        )
    if opening_seed_target_per_worker < 1:
        raise ValueError("opening_seed_target_per_worker debe ser al menos 1")
    if task_distance_penalty < 0:
        raise ValueError("task_distance_penalty no puede ser negativo")
    if task_on_target_bonus < 0:
        raise ValueError("task_on_target_bonus no puede ser negativo")
    if not 0.0 <= planned_sale_budget_fraction <= 1.0:
        raise ValueError("planned_sale_budget_fraction debe estar entre 0 y 1")
    if sell_interval_hours < 1:
        raise ValueError("sell_interval_hours debe ser al menos 1")
    if sell_min_shed_total < 1:
        raise ValueError("sell_min_shed_total debe ser al menos 1")
    if sell_max_units_per_item < 1:
        raise ValueError("sell_max_units_per_item debe ser al menos 1")
    if fertilizer_sell_reserve < 0:
        raise ValueError("fertilizer_sell_reserve no puede ser negativo")
    if fertilizer_collection_priority < 0:
        raise ValueError("fertilizer_collection_priority no puede ser negativo")
    if animal_harvest_priority < 0:
        raise ValueError("animal_harvest_priority no puede ser negativo")
    if worker_diagnostics_max_day < 0:
        raise ValueError("worker_diagnostics_max_day no puede ser negativo")
    if first_expansion_min_day < 0:
        raise ValueError("first_expansion_min_day no puede ser negativo")
    if first_expansion_min_productive_tiles < 0:
        raise ValueError(
            "first_expansion_min_productive_tiles no puede ser negativo"
        )

    opponent_name = agent_b
    agent_b = resolve_opponent(agent_b)

    if workers is None:
        workers = default_workers()

    if workers < 1:
        raise ValueError("workers debe ser al menos 1")

    workers = min(workers, num_seeds)

    rows = []
    started_at = time.perf_counter()

    print()
    print("=" * 60)
    print("GRANJUNA BENCHMARK")
    print("=" * 60)

    print(f"Seeds:       {num_seeds}")
    print(f"Seed range:  {seed_start}..{seed_start + num_seeds - 1}")
    print(f"Partidas:    {num_seeds * 2}")
    print(f"Opponent:    {opponent_name}")
    print(f"Workers:     {workers}")
    print(f"Time exp:    {time_exponent:.2f}")
    print(f"Melon weight:{melon_score_weight:>7.2f}")
    print(f"Feed Wheat weight:{animal_feed_wheat_score_weight:>3.2f}")
    print(f"Early hire floor:{early_hire_floor:>3}")
    print(f"Melon hire floor:{melon_phase_hire_floor:>3}")
    print(f"Animal hire floor:{animal_phase_hire_floor:>2}")
    print(f"Animal hire day: {animal_phase_hire_min_day:>3}")
    print(f"Animal hire end: {animal_phase_hire_max_day:>3}")
    print(f"Cow shock hire floor:{cow_shock_hire_floor:>2}")
    print(f"Land min day:{first_expansion_min_day:>5}")
    print(f"Land min productive:{first_expansion_min_productive_tiles:>3}")
    print(f"Third quadrant: {'on' if enable_third_quadrant else 'off'}")
    print(f"Goose branch: {'on' if enable_goose_branch else 'off'}")
    print(f"Max cows:     {max_cows}")
    print(f"Early cow cap:{early_cow_capacity:>3}")
    print(f"Cow full day: {cow_full_capacity_day}")
    print(f"Max sheep:    {max_sheep}")
    print(f"Cow min day:  {cow_branch_min_day}")
    print(f"Cow min left: {cow_min_days_left_to_buy}")
    print(f"Cow priority: {cow_entry_priority}")
    print(f"Feed wheat buffer: {animal_feed_wheat_buffer}")
    print(f"Feed purchase interval: {animal_feed_purchase_interval_hours}")
    print(f"Feed purchase offset: {animal_feed_purchase_hour_offset}")
    print(f"Feed purchase min left: {animal_feed_purchase_min_days_left}")
    print(f"Wheat sell reserve/animal: {animal_wheat_sell_reserve_per_animal}")
    print(f"Near-shed pastures: {'on' if prefer_near_shed_pastures else 'off'}")
    print(f"Early pasture reserved tiles: {early_pasture_reserved_tiles}")
    print(f"Pickup wheat priority: {pickup_wheat_priority}")
    print(f"Care priority: {care_priority}")
    print(f"Forced Wheat purchase last day: {forced_wheat_purchase_last_day}")
    print(f"Opening seed target/worker: {opening_seed_target_per_worker}")
    print(f"Task distance penalty: {task_distance_penalty}")
    print(f"Task on-target bonus: {task_on_target_bonus}")
    print(f"Global greedy assignment: {'on' if global_greedy_assignment else 'off'}")
    print(f"Optimal global assignment: {'on' if optimal_global_assignment else 'off'}")
    print(
        "Reoptimize selected task workers: "
        f"{'on' if reoptimize_selected_task_workers else 'off'}"
    )
    print(f"Planned sale budget fraction: {planned_sale_budget_fraction:.2f}")
    print(f"Sell interval hours: {sell_interval_hours}")
    print(f"Sell minimum shed total: {sell_min_shed_total}")
    print(f"Sell maximum units per item: {sell_max_units_per_item}")
    print(f"Fertilizer sell reserve: {fertilizer_sell_reserve}")
    print(f"Fertilizer collection priority: {fertilizer_collection_priority}")
    print(f"Animal harvest priority: {animal_harvest_priority}")
    print(
        "Fertilizer collection: "
        f"{'on' if enable_fertilizer_collection else 'off'}"
    )
    print()

    seeds = range(seed_start, seed_start + num_seeds)

    if workers == 1:
        for completed, seed in enumerate(seeds, start=1):
            rows.extend(
                run_seed(
                    seed,
                    agent_a,
                    agent_b,
                    collect_telemetry=telemetry_filename is not None,
                    time_exponent=time_exponent,
                    melon_score_weight=melon_score_weight,
                    animal_feed_wheat_score_weight=(
                        animal_feed_wheat_score_weight
                    ),
                    early_hire_floor=early_hire_floor,
                    melon_phase_hire_floor=melon_phase_hire_floor,
                    animal_phase_hire_floor=animal_phase_hire_floor,
                    animal_phase_hire_min_day=animal_phase_hire_min_day,
                    animal_phase_hire_max_day=animal_phase_hire_max_day,
                    cow_shock_hire_floor=cow_shock_hire_floor,
                    first_expansion_min_day=first_expansion_min_day,
          first_expansion_min_productive_tiles=(first_expansion_min_productive_tiles),
                    first_expansion_min_days_left=first_expansion_min_days_left,
                    first_expansion_reserve_cash=first_expansion_reserve_cash,
                    enable_goose_branch=enable_goose_branch,
                    enable_third_quadrant=enable_third_quadrant,
                    max_cows=max_cows,
                    max_sheep=max_sheep,
                    early_cow_capacity=early_cow_capacity,
                    cow_full_capacity_day=cow_full_capacity_day,
                    cow_branch_min_day=cow_branch_min_day,
                    cow_min_days_left_to_buy=cow_min_days_left_to_buy,
                    cow_entry_priority=cow_entry_priority,
                    animal_feed_wheat_buffer=animal_feed_wheat_buffer,
                    animal_feed_purchase_interval_hours=(
                        animal_feed_purchase_interval_hours
                    ),
                    animal_feed_purchase_hour_offset=(
                        animal_feed_purchase_hour_offset
                    ),
                    animal_feed_purchase_min_days_left=(
                        animal_feed_purchase_min_days_left
                    ),
                    animal_wheat_sell_reserve_per_animal=(
                        animal_wheat_sell_reserve_per_animal
                    ),
                    prefer_near_shed_pastures=prefer_near_shed_pastures,
                    early_pasture_reserved_tiles=early_pasture_reserved_tiles,
                    pickup_wheat_priority=pickup_wheat_priority,
                    care_priority=care_priority,
                    forced_wheat_purchase_last_day=(
                        forced_wheat_purchase_last_day
                    ),
                    opening_seed_target_per_worker=(
                        opening_seed_target_per_worker
                    ),
                    task_distance_penalty=task_distance_penalty,
                    task_on_target_bonus=task_on_target_bonus,
                    global_greedy_assignment=global_greedy_assignment,
                    optimal_global_assignment=optimal_global_assignment,
                    reoptimize_selected_task_workers=(
                        reoptimize_selected_task_workers
                    ),
                    planned_sale_budget_fraction=planned_sale_budget_fraction,
                    sell_interval_hours=sell_interval_hours,
                    sell_min_shed_total=sell_min_shed_total,
                    sell_max_units_per_item=sell_max_units_per_item,
                    fertilizer_sell_reserve=fertilizer_sell_reserve,
                    fertilizer_collection_priority=fertilizer_collection_priority,
                    animal_harvest_priority=animal_harvest_priority,
                    enable_fertilizer_application=enable_fertilizer_application,
                    enable_fertilizer_collection=enable_fertilizer_collection,
                    collect_land_diagnostics=collect_land_diagnostics,
                    collect_worker_diagnostics=collect_worker_diagnostics,
                    worker_diagnostics_max_day=worker_diagnostics_max_day,
                )
            )
            print(
                f"\rSeeds completadas: {completed}/{num_seeds}",
                end="",
                flush=True,
            )
    else:
        with ProcessPoolExecutor(max_workers=workers) as executor:
            futures = {
                executor.submit(
                    run_seed,
                    seed,
                    agent_a,
                    agent_b,
                    telemetry_filename is not None,
                    time_exponent,
                    melon_score_weight,
                    animal_feed_wheat_score_weight,
                    early_hire_floor,
                    melon_phase_hire_floor,
                    animal_phase_hire_floor,
                    animal_phase_hire_min_day,
                    animal_phase_hire_max_day,
                    cow_shock_hire_floor,
                    first_expansion_min_day,
                    first_expansion_min_productive_tiles,
                    enable_goose_branch,
                    enable_third_quadrant,
                    max_cows,
                    early_cow_capacity,
                    cow_full_capacity_day,
                    max_sheep,
                    cow_branch_min_day,
                    cow_min_days_left_to_buy,
                    cow_entry_priority,
                    animal_feed_wheat_buffer,
                    animal_feed_purchase_interval_hours,
                    animal_feed_purchase_hour_offset,
                    animal_feed_purchase_min_days_left,
                    animal_wheat_sell_reserve_per_animal,
                    prefer_near_shed_pastures,
                    early_pasture_reserved_tiles,
                    pickup_wheat_priority,
                    care_priority,
                    forced_wheat_purchase_last_day,
                    opening_seed_target_per_worker,
                    task_distance_penalty,
                    task_on_target_bonus,
                    global_greedy_assignment,
                    optimal_global_assignment,
                    reoptimize_selected_task_workers,
                    planned_sale_budget_fraction,
                    sell_interval_hours,
                    sell_min_shed_total,
                    sell_max_units_per_item,
                    fertilizer_sell_reserve,
                    fertilizer_collection_priority,
                    animal_harvest_priority,
                    enable_fertilizer_application,
                    enable_fertilizer_collection,
                    collect_land_diagnostics,
                    collect_worker_diagnostics,
                    worker_diagnostics_max_day,
                ): seed
                for seed in seeds
            }

            for completed, future in enumerate(
                as_completed(futures),
                start=1,
            ):
                seed = futures[future]

                try:
                    rows.extend(future.result())
                except Exception as exc:
                    raise RuntimeError(
                        f"Fallo al ejecutar la seed {seed}"
                    ) from exc

                print(
                    f"\rSeeds completadas: {completed}/{num_seeds}",
                    end="",
                    flush=True,
                )

    # as_completed devuelve las seeds en orden de finalizacion.
    # Ordenarlas mantiene un CSV determinista y facil de comparar.
    rows.sort(key=lambda row: (row["seed"], row["seat_a"]))

    telemetry_records = []
    for row in rows:
        telemetry = row.pop("_telemetry", None)
        if telemetry is not None:
            telemetry_records.append(
                {
                    "seed": row["seed"],
                    "seat_a": row["seat_a"],
                    **telemetry,
                }
            )

    print()
    print(f"Tiempo:      {time.perf_counter() - started_at:.2f} s")
    print()

    # ========================================================
    # ESTADISTICAS
    # ========================================================

    wins = sum(r["result"] == "WIN" for r in rows)
    losses = sum(r["result"] == "LOSS" for r in rows)
    draws = sum(r["result"] == "DRAW" for r in rows)

    rewards_a = [
        r["reward_a"]
        for r in rows
    ]

    rewards_b = [
        r["reward_b"]
        for r in rows
    ]

    margins = [
        r["margin"]
        for r in rows
    ]

    margins_by_seed = {}
    for row in rows:
        margins_by_seed.setdefault(row["seed"], []).append(row["margin"])
    paired_margins = [
        statistics.mean(seed_margins)
        for _, seed_margins in sorted(margins_by_seed.items())
    ]

    games = len(rows)

    win_rate = wins / games if games else 0

    # --------------------------------------------------------
    # Rendimiento dependiendo del asiento
    # --------------------------------------------------------

    seat0 = [
        r
        for r in rows
        if r["seat_a"] == 0
    ]

    seat1 = [
        r
        for r in rows
        if r["seat_a"] == 1
    ]

    seat0_win_rate = (
        sum(r["result"] == "WIN" for r in seat0)
        / len(seat0)
    )

    seat1_win_rate = (
        sum(r["result"] == "WIN" for r in seat1)
        / len(seat1)
    )

    # ========================================================
    # MOSTRAR RESULTADOS
    # ========================================================

    print("=" * 60)
    print("RESULTADOS")
    print("=" * 60)

    print()
    print(f"Partidas:       {games}")
    print(f"Victorias:      {wins}")
    print(f"Derrotas:       {losses}")
    print(f"Empates:        {draws}")

    print()

    print(
        f"Win Rate:       "
        f"{win_rate * 100:6.2f}%"
    )

    print(
        f"WR como P0:     "
        f"{seat0_win_rate * 100:6.2f}%"
    )

    print(
        f"WR como P1:     "
        f"{seat1_win_rate * 100:6.2f}%"
    )

    print()

    print("-" * 60)
    print("DINERO")
    print("-" * 60)

    print(
        f"Nuestro medio:  "
        f"${statistics.mean(rewards_a):,.2f}"
    )

    print(
        f"Rival medio:    "
        f"${statistics.mean(rewards_b):,.2f}"
    )

    print()

    print("-" * 60)
    print("SHED FINAL (PRODUCTOS VENDIBLES)")
    print("-" * 60)

    print(
        f"Items nuestros: "
        f"{statistics.mean(r['final_shed_count_a'] for r in rows):,.2f}"
    )

    print(
        f"Valor spot:     "
        f"${statistics.mean(r['final_shed_spot_value_a'] for r in rows):,.2f}"
    )

    print(
        f"Con sobrantes:  "
        f"{sum(r['final_shed_count_a'] > 0 for r in rows)}/{games}"
    )

    print()

    print("-" * 60)
    print("MARGEN")
    print("-" * 60)

    print(
        f"Medio:          "
        f"${statistics.mean(margins):+,.2f}"
    )

    print(
        f"Mediana:        "
        f"${statistics.median(margins):+,.2f}"
    )

    print(
        f"P10:            "
        f"${percentile(margins, 0.10):+,.2f}"
    )

    print(
        f"P25:            "
        f"${percentile(margins, 0.25):+,.2f}"
    )

    print(
        f"P50:            "
        f"${percentile(margins, 0.50):+,.2f}"
    )

    print(
        f"P75:            "
        f"${percentile(margins, 0.75):+,.2f}"
    )

    print(
        f"P90:            "
        f"${percentile(margins, 0.90):+,.2f}"
    )

    print()

    print(
        f"Peor partida:   "
        f"${min(margins):+,.2f}"
    )

    print(
        f"Mejor partida:  "
        f"${max(margins):+,.2f}"
    )

    print()

    print("-" * 60)
    print("MARGEN EMPAREJADO POR SEED")
    print("-" * 60)

    print(
        f"Media:          "
        f"${statistics.mean(paired_margins):+,.2f}"
    )

    print(
        f"Mediana:        "
        f"${statistics.median(paired_margins):+,.2f}"
    )

    print(
        f"Seeds positivas:"
        f" {sum(margin > 0 for margin in paired_margins)}/{len(paired_margins)}"
    )

    print(
        f"Seeds negativas:"
        f" {sum(margin < 0 for margin in paired_margins)}/{len(paired_margins)}"
    )

    print(
        f"Seeds neutras:  "
        f" {sum(margin == 0 for margin in paired_margins)}/{len(paired_margins)}"
    )

    print()

    # ========================================================
    # CSV
    # ========================================================

    if save_csv:

        path = Path(csv_filename)

        with path.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as f:

            writer = csv.DictWriter(
                f,
                fieldnames=(
                    BASE_RESULT_FIELDS
                    + (LAND_DIAGNOSTIC_FIELDS if collect_land_diagnostics else [])
                    + (
                        WORKER_DIAGNOSTIC_FIELDS
                        if collect_worker_diagnostics
                        else []
                    )
                ),
            )

            writer.writeheader()
            writer.writerows(rows)

        print(
            f"Resultados guardados en: "
            f"{path.resolve()}"
        )

    if telemetry_filename is not None:
        telemetry_path = Path(telemetry_filename)
        telemetry_path.parent.mkdir(parents=True, exist_ok=True)

        with telemetry_path.open("w", encoding="utf-8") as f:
            json.dump(
                telemetry_records,
                f,
                ensure_ascii=False,
                indent=2,
            )

        print(
            f"Telemetria guardada en: "
            f"{telemetry_path.resolve()}"
        )

    return rows


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--seeds",
        type=int,
        default=100,
        help="Numero de seeds. Cada seed juega 2 partidas.",
    )

    parser.add_argument(
        "--candidate",
        type=str,
        default="modular",
        choices=[
            "modular",
            "baseline_v0",
            "baseline_v1",
            "baseline_v2",
            "baseline_v3",
            "baseline_v4",
            "baseline_v5",
            "baseline_v6",
            "baseline_v7",
            "baseline_v8",
            "baseline_v9",
            "baseline_v10",
            "baseline_v11",
            "baseline_v12",
            "baseline_v13",
            "baseline_v14",
            "baseline_v15",
            "baseline_v16",
            "baseline_v17",
            "baseline_v18",
            "baseline_v19",
            "baseline_v20",
            "baseline_v21",
            "baseline_v22",
            "baseline_v23",
            "baseline_v24",
            "baseline_v25",
            "baseline_v26",
            "baseline_v27",
            "baseline_v28",
            "baseline_v29",
            "baseline_v30",
            "baseline_v31",
            "baseline_v32",
        ],
        help="Agente candidato modular o baseline autocontenida congelada.",
    )

    parser.add_argument(
        "--opponent",
        type=str,
        default="starter",
        choices=[
            "starter",
            "random",
            "pass",
            "baseline_v0",
            "baseline_v1",
            "baseline_v2",
            "baseline_v3",
            "baseline_v4",
            "baseline_v5",
            "baseline_v6",
            "baseline_v7",
            "baseline_v8",
            "baseline_v9",
            "baseline_v10",
            "baseline_v11",
            "baseline_v12",
            "baseline_v13",
            "baseline_v14",
            "baseline_v15",
            "baseline_v16",
            "baseline_v17",
            "baseline_v18",
            "baseline_v19",
            "baseline_v20",
            "baseline_v21",
            "baseline_v22",
            "baseline_v23",
            "baseline_v24",
            "baseline_v25",
            "baseline_v26",
            "baseline_v27",
            "baseline_v28",
            "baseline_v29",
            "baseline_v30",
            "baseline_v31",
            "baseline_v32",
        ],
    )

    parser.add_argument(
        "--csv",
        type=str,
        default="benchmark_results.csv",
    )

    parser.add_argument(
        "--seed-start",
        type=int,
        default=0,
        help="Primera seed del rango determinista.",
    )

    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help=(
            "Procesos paralelos. Por defecto usa tres cuartos de las "
            "CPU logicas. Usa 1 para ejecucion secuencial."
        ),
    )

    parser.add_argument(
        "--telemetry",
        type=str,
        default=None,
        help="JSON opcional con snapshots diarios de diagnostico.",
    )

    parser.add_argument(
        "--time-exponent",
        type=float,
        default=2.10,
        help="Exponente temporal experimental del candidato.",
    )

    parser.add_argument(
        "--melon-score-weight",
        type=float,
        default=1.0,
        help="Multiplicador experimental del score de Melon; promovido: 1.0.",
    )

    parser.add_argument(
        "--animal-feed-wheat-score-weight", type=float, default=1.60,
        help="Multiplicador del score Wheat cuando hay animales; V26: 1.60.",
    )

    parser.add_argument(
        "--early-hire-floor",
        type=int,
        default=1,
        help="Mínimo de workers deseado durante los días 0–5.",
    )

    parser.add_argument(
        "--melon-phase-hire-floor",
        type=int,
        default=7,
        help="Mínimo de workers deseado durante los días 4–8 (promovido: 7).",
    )

    parser.add_argument(
        "--animal-phase-hire-floor",
        type=int,
        default=8,
        help="Mínimo de workers deseado desde el día 15 (promovido en V29: 8).",
    )

    parser.add_argument(
        "--animal-phase-hire-min-day",
        type=int,
        default=15,
        help="Primer día del floor animal tardío (promovido: 15).",
    )

    parser.add_argument(
        "--animal-phase-hire-max-day",
        type=int,
        default=27,
        help="Último día del floor animal tardío (control V9: 27).",
    )

    parser.add_argument(
        "--cow-shock-hire-floor",
        type=int,
        default=1,
        help="Floor puente desde COW_FULL_CAPACITY_DAY hasta la fase animal.",
    )

    parser.add_argument(
        "--first-expansion-min-day",
        type=int,
        default=0,
        help="Primer día permitido para comprar el primer terreno extra.",
    )

    parser.add_argument(
        "--first-expansion-min-days-left",
        type=int,
        default=15,
        help="Dias minimos restantes para comprar",
    )
    parser.add_argument(
        "--first-expansion-reserve-cash",
        type=float,
        default=500.0,
        help="Efectivo minimo requerido despues de pagar 1000",
    )
    parser.add_argument(
        "--first-expansion-min-productive-tiles",
        type=int,
        default=26,
        help="Umbral de primera expansión; 26 la desactiva (promovido).",
    )

    goose_group = parser.add_mutually_exclusive_group()
    goose_group.add_argument(
        "--enable-goose-branch",
        dest="enable_goose_branch",
        action="store_true",
        help="Activa experimentalmente la rama Goose.",
    )
    goose_group.add_argument(
        "--disable-goose-branch",
        dest="enable_goose_branch",
        action="store_false",
        help="Mantiene desactivada la rama Goose promovida.",
    )
    parser.set_defaults(enable_goose_branch=False)

    third_group = parser.add_mutually_exclusive_group()
    third_group.add_argument(
        "--enable-third-quadrant",
        dest="enable_third_quadrant",
        action="store_true",
        help="Activa experimentalmente la transición de 2 a 3 cuadrantes.",
    )
    third_group.add_argument(
        "--disable-third-quadrant",
        dest="enable_third_quadrant",
        action="store_false",
        help="Mantiene desactivado el tercer cuadrante promovido.",
    )
    parser.set_defaults(enable_third_quadrant=False)

    parser.add_argument(
        "--max-cows",
        type=int,
        default=16,
        help=(
            "Objetivo máximo de Cow simultáneas; promovido en V28: 16."
        ),
    )

    parser.add_argument(
        "--early-cow-capacity",
        type=int,
        default=8,
        help="Capacidad Cow antes del día 8; promovido en V12: 8.",
    )

    parser.add_argument(
        "--cow-full-capacity-day",
        type=int,
        default=12,
        help="Día desde el que se habilita MAX_COWS completo; promovido en V30: 12.",
    )

    parser.add_argument(
        "--max-sheep", type=int, default=0,
        help="Capacidad incremental experimental de Sheep; 0 reproduce V7.",
    )

    parser.add_argument(
        "--cow-branch-min-day",
        type=int,
        default=6,
        help="Primer día elegible para construir/comprar Cow; promovido en V12: 6.",
    )

    parser.add_argument(
        "--cow-min-days-left-to-buy", type=int, default=9,
        help="Horizonte mínimo restante para comprar Cow; promovido: 9.",
    )

    parser.add_argument(
        "--cow-entry-priority", type=int, default=1050,
        help="Prioridad de BUILD/PICKUP/PLACE Cow; promovida: 1050.",
    )

    parser.add_argument(
        "--animal-feed-wheat-buffer", type=int, default=2,
        help="Stock objetivo de Wheat por animal para alimentación; control V15: 2.",
    )

    parser.add_argument(
        "--animal-feed-purchase-interval-hours", type=int, default=12,
        help="Cadencia horaria para reponer Wheat animal; Baseline V31: 12.",
    )

    parser.add_argument(
        "--animal-feed-purchase-hour-offset", type=int, default=0,
        help="Fase horaria experimental de la cadencia de compra de Wheat.",
    )

    parser.add_argument(
        "--animal-feed-purchase-min-days-left", type=int, default=7,
        help="Horizonte mínimo restante para comprar Wheat animal; V27: 7.",
    )

    parser.add_argument(
        "--animal-wheat-sell-reserve-per-animal", type=int, default=2,
        help="Unidades de Wheat reservadas por animal antes de vender; control V27: 2.",
    )

    pasture_layout_group = parser.add_mutually_exclusive_group()
    pasture_layout_group.add_argument(
        "--prefer-near-shed-pastures",
        dest="prefer_near_shed_pastures",
        action="store_true",
        help="Reserva las casillas vacías más cercanas al cobertizo para pastos.",
    )
    pasture_layout_group.add_argument(
        "--legacy-pasture-layout",
        dest="prefer_near_shed_pastures",
        action="store_false",
        help="Mantiene la selección histórica por orden de recorrido.",
    )
    parser.set_defaults(prefer_near_shed_pastures=False)

    parser.add_argument(
        "--early-pasture-reserved-tiles", type=int, default=0,
        help="Casillas iniciales que se mantienen libres hasta la rama Cow; control V27: 0.",
    )

    parser.add_argument(
        "--pickup-wheat-priority", type=int, default=600,
        help="Prioridad base de PICKUP WHEAT; recibe +200 cuando hay animales sin alimentar.",
    )

    parser.add_argument(
        "--care-priority", type=int, default=700,
        help="Prioridad de CARE para animales; control V15: 700.",
    )

    parser.add_argument(
        "--forced-wheat-purchase-last-day", type=int, default=-1,
        help=(
            "Último día que MARKET fuerza compras de Wheat; "
            "-1 desactiva la regla y reproduce el campeón promovido V16."
        ),
    )

    parser.add_argument(
        "--opening-seed-target-per-worker", type=int, default=3,
        help="Target de semillas por worker solo durante días 0–3; V16: 3.",
    )

    fertilizer_group = parser.add_mutually_exclusive_group()
    fertilizer_group.add_argument("--enable-fertilizer-application", dest="enable_fertilizer_application", action="store_true")
    fertilizer_group.add_argument("--disable-fertilizer-application", dest="enable_fertilizer_application", action="store_false")
    parser.set_defaults(enable_fertilizer_application=False)

    collection_group = parser.add_mutually_exclusive_group()
    collection_group.add_argument(
        "--enable-fertilizer-collection",
        dest="enable_fertilizer_collection",
        action="store_true",
    )
    collection_group.add_argument(
        "--disable-fertilizer-collection",
        dest="enable_fertilizer_collection",
        action="store_false",
    )
    parser.set_defaults(enable_fertilizer_collection=True)

    parser.add_argument(
        "--land-diagnostics",
        action="store_true",
        help="Añade al CSV diagnósticos ligeros de terreno y MOVE.",
    )

    parser.add_argument(
        "--worker-diagnostics",
        action="store_true",
        help="Añade diagnósticos ligeros de workers hasta el día configurado.",
    )

    parser.add_argument(
        "--worker-diagnostics-max-day",
        type=int,
        default=8,
        help="Último día incluido en los diagnósticos ligeros de workers.",
    )

    parser.add_argument(
        "--task-distance-penalty",
        type=int,
        default=50,
        help="Penalización por paso Manhattan en el asignador greedy (promovido en V21: 50).",
    )

    parser.add_argument(
        "--task-on-target-bonus",
        type=int,
        default=150,
        help="Bonus para ejecutar una tarea en la casilla actual.",
    )

    global_assignment_group = parser.add_mutually_exclusive_group()
    global_assignment_group.add_argument(
        "--global-greedy-assignment",
        dest="global_greedy_assignment",
        action="store_true",
        help="Selecciona globalmente el mejor par worker-tarea.",
    )
    global_assignment_group.add_argument(
        "--sequential-greedy-assignment",
        dest="global_greedy_assignment",
        action="store_false",
        help="Usa el orden histórico farmer/hands del asignador.",
    )
    parser.set_defaults(global_greedy_assignment=True)

    optimal_assignment_group = parser.add_mutually_exclusive_group()
    optimal_assignment_group.add_argument(
        "--optimal-global-assignment",
        dest="optimal_global_assignment",
        action="store_true",
        help="Maximiza el conjunto completo de pares worker-tarea por turno.",
    )
    optimal_assignment_group.add_argument(
        "--greedy-global-assignment",
        dest="optimal_global_assignment",
        action="store_false",
        help="Mantiene el matching global greedy promovido.",
    )
    parser.set_defaults(optimal_global_assignment=False)

    selected_task_assignment_group = parser.add_mutually_exclusive_group()
    selected_task_assignment_group.add_argument(
        "--reoptimize-selected-task-workers",
        dest="reoptimize_selected_task_workers",
        action="store_true",
        help="Conserva las tareas greedy y optimiza solo sus workers.",
    )
    selected_task_assignment_group.add_argument(
        "--keep-greedy-task-workers",
        dest="reoptimize_selected_task_workers",
        action="store_false",
        help="Mantiene también los workers elegidos por el greedy global.",
    )
    parser.set_defaults(reoptimize_selected_task_workers=False)

    parser.add_argument(
        "--planned-sale-budget-fraction",
        type=float,
        default=0.0,
        help="Fracción del valor spot de ventas ya encoladas utilizable al planificar.",
    )

    parser.add_argument(
        "--sell-interval-hours",
        type=int,
        default=1,
        help="Cadencia horaria de ventas periódicas; promovida en V22: 1.",
    )

    parser.add_argument(
        "--sell-min-shed-total",
        type=int,
        default=10,
        help="Inventario vendible mínimo para activar una venta periódica.",
    )

    parser.add_argument(
        "--sell-max-units-per-item",
        type=int,
        default=50,
        help="Máximo vendido por producto y activación; promovido en V23: 50.",
    )

    parser.add_argument(
        "--fertilizer-sell-reserve",
        type=int,
        default=0,
        help="Unidades de Fertilizer reservadas hasta los últimos tres días.",
    )

    parser.add_argument(
        "--fertilizer-collection-priority",
        type=int,
        default=500,
        help="Prioridad de las tareas COLLECT_FERTILIZER; control V32: 500.",
    )

    parser.add_argument(
        "--animal-harvest-priority",
        type=int,
        default=650,
        help="Prioridad HARVEST animal cuando su almacenamiento aún no está lleno.",
    )

    args = parser.parse_args()

    benchmark(
        agent_a=resolve_candidate(args.candidate),
        agent_b=args.opponent,
        num_seeds=args.seeds,
        csv_filename=args.csv,
        workers=args.workers,
        telemetry_filename=args.telemetry,
        seed_start=args.seed_start,
        time_exponent=args.time_exponent,
        melon_score_weight=args.melon_score_weight,
        animal_feed_wheat_score_weight=args.animal_feed_wheat_score_weight,
        early_hire_floor=args.early_hire_floor,
        melon_phase_hire_floor=args.melon_phase_hire_floor,
        animal_phase_hire_floor=args.animal_phase_hire_floor,
        animal_phase_hire_min_day=args.animal_phase_hire_min_day,
        animal_phase_hire_max_day=args.animal_phase_hire_max_day,
        cow_shock_hire_floor=args.cow_shock_hire_floor,
        first_expansion_min_day=args.first_expansion_min_day,
        first_expansion_min_days_left=args.first_expansion_min_days_left,
          first_expansion_reserve_cash=args.first_expansion_reserve_cash,
          first_expansion_min_productive_tiles=(
            args.first_expansion_min_productive_tiles
        ),
        enable_goose_branch=args.enable_goose_branch,
        enable_third_quadrant=args.enable_third_quadrant,
        max_cows=args.max_cows,
        max_sheep=args.max_sheep,
        early_cow_capacity=args.early_cow_capacity,
        cow_full_capacity_day=args.cow_full_capacity_day,
        cow_branch_min_day=args.cow_branch_min_day,
        cow_min_days_left_to_buy=args.cow_min_days_left_to_buy,
        cow_entry_priority=args.cow_entry_priority,
        animal_feed_wheat_buffer=args.animal_feed_wheat_buffer,
        animal_feed_purchase_interval_hours=(
            args.animal_feed_purchase_interval_hours
        ),
        animal_feed_purchase_hour_offset=(
            args.animal_feed_purchase_hour_offset
        ),
        animal_feed_purchase_min_days_left=(
            args.animal_feed_purchase_min_days_left
        ),
        animal_wheat_sell_reserve_per_animal=(
            args.animal_wheat_sell_reserve_per_animal
        ),
        prefer_near_shed_pastures=args.prefer_near_shed_pastures,
        early_pasture_reserved_tiles=args.early_pasture_reserved_tiles,
        pickup_wheat_priority=args.pickup_wheat_priority,
        care_priority=args.care_priority,
        forced_wheat_purchase_last_day=(
            args.forced_wheat_purchase_last_day
        ),
        opening_seed_target_per_worker=args.opening_seed_target_per_worker,
        task_distance_penalty=args.task_distance_penalty,
        task_on_target_bonus=args.task_on_target_bonus,
        global_greedy_assignment=args.global_greedy_assignment,
        optimal_global_assignment=args.optimal_global_assignment,
        reoptimize_selected_task_workers=(
            args.reoptimize_selected_task_workers
        ),
        planned_sale_budget_fraction=args.planned_sale_budget_fraction,
        sell_interval_hours=args.sell_interval_hours,
        sell_min_shed_total=args.sell_min_shed_total,
        sell_max_units_per_item=args.sell_max_units_per_item,
        fertilizer_sell_reserve=args.fertilizer_sell_reserve,
        fertilizer_collection_priority=args.fertilizer_collection_priority,
        animal_harvest_priority=args.animal_harvest_priority,
        enable_fertilizer_application=args.enable_fertilizer_application,
        enable_fertilizer_collection=args.enable_fertilizer_collection,
        collect_land_diagnostics=args.land_diagnostics,
        collect_worker_diagnostics=args.worker_diagnostics,
        worker_diagnostics_max_day=args.worker_diagnostics_max_day,
    )
