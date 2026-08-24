"""
Planner v4 — Fixed critical issues:
  1. Budget control: don't overspend on seeds/land/animals
  2. Plant-water-harvest cycle: focus on getting wheat growing first
  3. Goose workflow: PICKUP from shed -> move to coop -> PLACE
  4. Hire enough workers for active tiles
  5. Sell harvested produce regularly
"""


from actions import ActionBuilder
from economy import Economy, CROP_DATA, ANIMAL_DATA
from board import Board
from state import SHED_ADJACENT


FIRST_EXPANSION_MIN_DAY = 0
FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = 26
EARLY_HIRE_FLOOR = 1
MELON_PHASE_HIRE_FLOOR = 7
ANIMAL_PHASE_HIRE_FLOOR = 8
ANIMAL_PHASE_HIRE_MIN_DAY = 15
ANIMAL_PHASE_HIRE_MAX_DAY = 27
COW_SHOCK_HIRE_FLOOR = 1
ENABLE_GOOSE_BRANCH = False
ENABLE_THIRD_QUADRANT = False
ENABLE_FERTILIZER_APPLICATION = False
ENABLE_FERTILIZER_COLLECTION = True
PREFER_NEAR_SHED_PASTURES = False
EARLY_PASTURE_RESERVED_TILES = 0
MAX_COWS = 16
EARLY_COW_CAPACITY = 8
COW_FULL_CAPACITY_DAY = 12
MAX_SHEEP = 0
COW_BRANCH_MIN_DAY = 6
COW_MIN_DAYS_LEFT_TO_BUY = 9
ANIMAL_FEED_WHEAT_BUFFER = 2
ANIMAL_FEED_PURCHASE_INTERVAL_HOURS = 12
ANIMAL_FEED_PURCHASE_HOUR_OFFSET = 0
ANIMAL_FEED_PURCHASE_MIN_DAYS_LEFT = 7
ANIMAL_WHEAT_SELL_RESERVE_PER_ANIMAL = 2
FORCED_WHEAT_PURCHASE_LAST_DAY = -1
OPENING_SEED_TARGET_PER_WORKER = 3
TASK_DISTANCE_PENALTY = 50
TASK_ON_TARGET_BONUS = 150
GLOBAL_GREEDY_ASSIGNMENT = True
OPTIMAL_GLOBAL_ASSIGNMENT = False
REOPTIMIZE_SELECTED_TASK_WORKERS = False
PLANNED_SALE_BUDGET_FRACTION = 0.0
SELL_INTERVAL_HOURS = 1
SELL_MIN_SHED_TOTAL = 10
SELL_MAX_UNITS_PER_ITEM = 50
FERTILIZER_SELL_RESERVE = 0

# Priority tiers
P_FEED_CRIT    = 1200   # Animal about to escape
P_WATER_CRIT   = 1100   # Plant about to die
P_FEED         = 900    # Normal animal feed
P_WATER        = 850    # Normal watering
P_HARVEST_FULL = 800    # Mature crop or full animal storage
P_CARE         = 700    # Animal care
P_HARVEST      = 650    # Available yield
P_ANIMAL_HARVEST = 650  # Available animal yield below full storage
P_COLLECT_FERT = 500    # Animal fertilizer
P_PLACE        = 480    # Place animal from inventory onto structure
P_PICKUP_GOOSE = 470    # Pick up goose from shed to place
P_BUILD_COOP   = 420    # Build new coop
P_COW_ENTRY    = 1050   # Complete paid Cow logistics before routine crop work
P_FERTILIZE    = 380    # Fertilize crop
P_PLANT        = 300    # Plant seed
P_DIG          = 100    # Remove weed
P_PICKUP_WHEAT = 600    # Pick up wheat for feeding (high if animals unfed)
P_DROP         = 200    # Drop items at shed


class Planner:
    def __init__(self, state):
        self.state = state
        self.eco = Economy(state)
        self.board = Board(state)
        self.market_actions = []

    def play(self):
        s = self.state
        day, hour = s.day, s.hour
        days_left = s.days_left
        money = s.money

        # ---- MARKET ----
        self._market(day, hour, days_left, money)

        # ---- TASKS ----
        tasks = self._make_tasks(day, hour, days_left)

        # ---- ASSIGN ----
        workers = [s.farmer] + s.hands
        actions = self._assign(workers, tasks, days_left)

        # ---- RESULT ----
        r = ActionBuilder.pass_turn()
        if actions:
            r.farmer = actions[0]
        if len(actions) > 1:
            r.hands = actions[1:]
        r.market = self.market_actions[:10]
        return r

    # ==============================================================
    # MARKET
    # ==============================================================
    def _market(self, day, hour, days_left, money):
        s = self.state
        animals = s.count_animals()
        n_geese = animals.get("GOOSE", 0)
        n_cows = animals.get("COW", 0)
        n_sheep = animals.get("SHEEP", 0)
        total_animals = sum(animals.values())
        empty = s.count_empty_tiles()
        shed = s.shed
        n_quads = s.num_quadrants
        n_plants = sum(s.count_plants().values())
        productive_tiles = n_plants + total_animals
        budget = money

        # ---- SELL (first, to get income) ----
        planned_sale_value = self._sell(days_left, hour, total_animals) or 0.0
        budget += planned_sale_value * PLANNED_SALE_BUDGET_FRACTION

        # ---- HIRE (start of day) ----
        if hour == 0 and days_left >= 2:
            n_workers = 1 + len(s.hands)
            # Need 1 worker per ~8 active tiles
            n_active = n_plants + total_animals * 2 + s.count_weeds()
            desired = max(1, min(4, (n_active + 4) // 8 + 1))
            if day <= 5:
                desired = max(desired, EARLY_HIRE_FLOOR)
            if 4 <= day <= 8:
                desired = max(desired, MELON_PHASE_HIRE_FLOOR)
            if COW_FULL_CAPACITY_DAY <= day < ANIMAL_PHASE_HIRE_MIN_DAY:
                desired = max(desired, COW_SHOCK_HIRE_FLOOR)
            if ANIMAL_PHASE_HIRE_MIN_DAY <= day <= ANIMAL_PHASE_HIRE_MAX_DAY:
                desired = max(desired, ANIMAL_PHASE_HIRE_FLOOR)
            hires_done = s.hires_today
            while n_workers < desired and budget >= self._fib(hires_done) + 50:
                cost = self._fib(hires_done)
                self.market_actions.append(["HIRE"])
                budget -= cost
                hires_done += 1
                n_workers += 1

        # ---- BUY LAND ----
        if (
            n_quads == 1
            and day >= FIRST_EXPANSION_MIN_DAY
            and productive_tiles >= FIRST_EXPANSION_MIN_PRODUCTIVE_TILES
            and days_left >= 15
            and budget >= 1500
        ):
            self.market_actions.append(["BUY_LAND"])
            budget -= 1000
        elif (
            ENABLE_THIRD_QUADRANT
            and n_quads == 2
            and days_left >= 12
            and budget >= 3000
        ):
            self.market_actions.append(["BUY_LAND"])
            budget -= 2000

        # ---- BUY SEEDS (conservative!) ----
        total_seeds = sum(s.seeds.values())
        # Only buy seeds if we have very few — workers can only plant ~1 per turn
        n_workers = 1 + len(s.hands)
        seed_target_per_worker = (
            OPENING_SEED_TARGET_PER_WORKER if day <= 3 else 3
        )
        seeds_needed = max(
            0, n_workers * seed_target_per_worker - total_seeds
        )
        if days_left >= 3 and seeds_needed > 0 and budget >= 200:
            # Early game: wheat. Later: best crop
            if day <= FORCED_WHEAT_PURCHASE_LAST_DAY:
                crop = "WHEAT"
            else:
                crop = self.eco.best_crop_for_days(days_left) or "WHEAT"

            cost_per = CROP_DATA[crop]["seed"]
            buy = min(seeds_needed, int((budget - 100) // cost_per), 8)
            if buy > 0:
                self.market_actions.append(["BUY_SEED", crop, buy])
                budget -= buy * cost_per

        # ---- BUY GEESE (only if we have coops ready) ----
        goose_in_shed = shed.get("GOOSE", 0)
        empty_coops = s.count_empty_structures().get("COOP", 0)
        # Only buy if we have empty coops AND don't already have geese waiting
        if (
            ENABLE_GOOSE_BRANCH
            and days_left >= 8
            and empty_coops > goose_in_shed
            and goose_in_shed < 2
        ):
            to_buy = min(2, empty_coops - goose_in_shed)
            for _ in range(to_buy):
                if budget >= 500:  # goose=300 + buffer
                    self.market_actions.append(["BUY_ANIMAL", "GOOSE", 1])
                    budget -= 300
                    goose_in_shed += 1

        # ---- BUY COWS (late-liquidity experiment) ----
        cow_target = max(0, int(MAX_COWS))
        if day < COW_FULL_CAPACITY_DAY:
            cow_target = min(cow_target, max(0, int(EARLY_COW_CAPACITY)))
        cow_in_shed = shed.get("COW", 0)
        cow_in_workers = sum(
            s.worker_has(index, "COW")
            for index in range(len(s.worker_inventories))
        )
        cow_waiting = cow_in_shed + cow_in_workers
        empty_pastures = s.count_empty_structures().get("PASTURE", 0)
        cows_owned = n_cows + cow_waiting
        if (
            cow_target > 0
            and day >= COW_BRANCH_MIN_DAY
            and days_left >= COW_MIN_DAYS_LEFT_TO_BUY
            and empty_pastures > cow_waiting
            and cows_owned < cow_target
        ):
            to_buy = min(
                cow_target - cows_owned,
                empty_pastures - cow_waiting,
            )
            for _ in range(to_buy):
                if budget >= 500:  # cow=400 + minimal operating buffer
                    self.market_actions.append(["BUY_ANIMAL", "COW", 1])
                    budget -= 400
                    cow_in_shed += 1
                    cow_waiting += 1
                    cows_owned += 1

        # ---- BUY SHEEP (incremental capacity on promoted Cow branch) ----
        sheep_target = max(0, int(MAX_SHEEP))

        sheep_in_shed = shed.get("SHEEP", 0)
        sheep_in_workers = sum(
            s.worker_has(index, "SHEEP")
            for index in range(len(s.worker_inventories))
        )
        sheep_waiting = sheep_in_shed + sheep_in_workers
        sheep_owned = n_sheep + sheep_waiting
        available_pastures = max(
            0, empty_pastures - cow_waiting - sheep_waiting
        )
        if (
            sheep_target > 0
            and day >= COW_BRANCH_MIN_DAY
            and days_left >= 7
            and available_pastures > 0
            and sheep_owned < sheep_target
        ):
            to_buy = min(sheep_target - sheep_owned, available_pastures)
            for _ in range(to_buy):
                if budget >= 600:  # sheep=500 + minimal operating buffer
                    self.market_actions.append(["BUY_ANIMAL", "SHEEP", 1])
                    budget -= 500
                    sheep_in_shed += 1
                    sheep_waiting += 1
                    sheep_owned += 1
                    available_pastures -= 1

        # ---- BUY WHEAT for animal feed ----
        if (
            total_animals > 0
            and days_left >= int(ANIMAL_FEED_PURCHASE_MIN_DAYS_LEFT)
            and (
                hour - int(ANIMAL_FEED_PURCHASE_HOUR_OFFSET)
            ) % max(1, int(ANIMAL_FEED_PURCHASE_INTERVAL_HOURS)) == 0
        ):
            wheat_in_shed = shed.get("WHEAT", 0)
            # Also count wheat in worker inventories
            wheat_total = wheat_in_shed
            for i in range(len(s.worker_inventories)):
                wheat_total += s.worker_has(i, "WHEAT")

            wheat_needed = max(
                0,
                total_animals * max(0, int(ANIMAL_FEED_WHEAT_BUFFER))
                - wheat_total,
            )
            if wheat_needed > 0:
                wheat_price = max(s.price("WHEAT"), 20)
                afford = min(wheat_needed, int((budget - 50) // wheat_price))
                if afford > 0:
                    self.market_actions.append(["BUY_PRODUCT", "WHEAT", afford])
                    budget -= afford * wheat_price

    # ==============================================================
    # SELL
    # ==============================================================
    def _sell(self, days_left, hour, total_animals):
        shed = self.state.shed
        total = sum(shed.values())

        force = days_left <= 1 or total >= 70
        periodic = (
            hour % max(1, int(SELL_INTERVAL_HOURS)) == 0
            and total >= max(1, int(SELL_MIN_SHED_TOTAL))
        )

        if not (force or periodic):
            return 0.0

        planned_value = 0.0
        for item, count in shed.items():
            if count <= 0:
                continue
            # Don't sell animals
            if item in ("GOOSE", "COW", "SHEEP"):
                continue
            # Reserve wheat for feed
            if item == "WHEAT" and days_left > 1 and total_animals > 0:
                reserve = total_animals * max(
                    0, int(ANIMAL_WHEAT_SELL_RESERVE_PER_ANIMAL)
                )
                count = max(0, count - reserve)
            # Reserve a bit of fertilizer
            if item == "FERTILIZER" and days_left > 3:
                count = max(0, count - max(0, int(FERTILIZER_SELL_RESERVE)))
            if count > 0:
                amount = min(count, max(1, int(SELL_MAX_UNITS_PER_ITEM)))
                self.market_actions.append(["SELL", item, amount])
                planned_value += amount * self.state.price(item)
        return planned_value

    # ==============================================================
    # TASK GENERATION
    # ==============================================================
    def _make_tasks(self, day, hour, days_left):
        tasks = []
        s = self.state
        shed = s.shed
        animals = s.count_animals()
        n_geese = animals.get("GOOSE", 0)
        n_cows = animals.get("COW", 0)
        n_sheep = animals.get("SHEEP", 0)
        total_animals = sum(animals.values())
        n_coops = 0
        empty_structures = s.count_empty_structures()
        n_pastures = (
            empty_structures.get("PASTURE", 0) + n_cows + n_sheep
        )
        cow_target = max(0, int(MAX_COWS))
        if day < COW_FULL_CAPACITY_DAY:
            cow_target = min(cow_target, max(0, int(EARLY_COW_CAPACITY)))
        sheep_target = max(0, int(MAX_SHEEP))

        early_pasture_reserved_positions = set()
        if day < COW_BRANCH_MIN_DAY and EARLY_PASTURE_RESERVED_TILES > 0:
            reservable = [
                tile
                for tile in self.board.all_tiles()
                if not tile.locked and (tile.x, tile.y) not in SHED_ADJACENT
            ]
            reservable.sort(key=lambda tile: (tile.y, tile.x))
            reserve_count = min(
                max(0, int(EARLY_PASTURE_RESERVED_TILES)),
                cow_target + sheep_target,
            )
            early_pasture_reserved_positions = {
                (tile.x, tile.y) for tile in reservable[:reserve_count]
            }

        preferred_pasture_positions = None
        if PREFER_NEAR_SHED_PASTURES:
            pasture_slots = max(
                0, cow_target + sheep_target - n_pastures
            )
            eligible = [
                tile
                for tile in self.board.all_tiles()
                if tile.empty and (tile.x, tile.y) not in SHED_ADJACENT
            ]
            eligible.sort(key=lambda tile: (
                min(
                    abs(tile.x - shed_x) + abs(tile.y - shed_y)
                    for shed_x, shed_y in SHED_ADJACENT
                ),
                tile.y,
                tile.x,
            ))
            preferred_pasture_positions = {
                (tile.x, tile.y) for tile in eligible[:pasture_slots]
            }

        # Track if any animals need feeding (affects PICKUP priority)
        any_animal_unfed = False

        for tile in self.board.all_tiles():
            if tile.locked:
                continue
            x, y = tile.x, tile.y

            # ---- EMPTY: plant or build ----
            if tile.empty:
                is_shed_adj = (x, y) in SHED_ADJACENT
                if (
                    cow_target + sheep_target > 0
                    and not is_shed_adj
                    and day >= COW_BRANCH_MIN_DAY
                    and days_left >= 9
                    and n_pastures < cow_target + sheep_target
                    and (
                        preferred_pasture_positions is None
                        or (x, y) in preferred_pasture_positions
                    )
                ):
                    tasks.append(
                        {"a": "BUILD_PASTURE", "x": x, "y": y, "p": P_COW_ENTRY}
                    )
                    n_pastures += 1
                # Build coops (max 4-6, not on shed tiles)
                elif (ENABLE_GOOSE_BRANCH and not is_shed_adj and n_coops < 4 and
                    n_geese + shed.get("GOOSE", 0) < 5 and
                    days_left >= 8 and day >= 1):
                    tasks.append({"a": "BUILD_COOP", "x": x, "y": y, "p": P_BUILD_COOP})
                    n_coops += 1  # don't generate too many coop tasks
                elif (
                    days_left >= 3
                    and hour < 23
                    and (x, y) not in early_pasture_reserved_positions
                ):
                    tasks.append({"a": "PLANT", "x": x, "y": y, "p": P_PLANT})

            # ---- WEED ----
            elif tile.is_weed:
                tasks.append({"a": "DIG", "x": x, "y": y, "p": P_DIG})

            # ---- PLANT ----
            elif tile.is_plant:
                crop = tile.crop
                age = day - (tile.planted_day or day)

                if not tile.watered:
                    p = P_WATER_CRIT if tile.consecutive_unwatered >= 1 else P_WATER
                    tasks.append({"a": "WATER", "x": x, "y": y, "p": p})

                if tile.yield_units > 0:
                    cd = CROP_DATA.get(crop, {})
                    if cd.get("ongoing"):
                        tasks.append({"a": "HARVEST", "x": x, "y": y, "p": P_HARVEST})
                    else:
                        mature = age >= cd.get("max_day", 4) if "max_day" in cd else age >= cd.get("first", 2)
                        ending = days_left <= 1
                        late = age >= cd.get("first", 2) and days_left <= 3
                        if mature or ending or late:
                            tasks.append({"a": "HARVEST", "x": x, "y": y, "p": P_HARVEST_FULL})

                # Fertilize if useful
                if (ENABLE_FERTILIZER_APPLICATION and
                    tile.fertilized_until_day < day and shed.get("FERTILIZER", 0) > 0):
                    cd = CROP_DATA.get(crop, {})
                    if not cd.get("ongoing") and age < cd.get("max_day", 99):
                        tasks.append({"a": "FERTILIZE", "x": x, "y": y, "p": P_FERTILIZE})

            # ---- EMPTY STRUCTURE ----
            elif tile.is_empty_structure:
                if tile.is_coop:
                    n_coops += 1
                    # Place goose if we have one in any worker inventory
                    if ENABLE_GOOSE_BRANCH and (
                        self._any_worker_has("GOOSE")
                        or shed.get("GOOSE", 0) > 0
                    ):
                        tasks.append({"a": "PLACE", "x": x, "y": y, "p": P_PLACE, "item": "GOOSE"})
                elif tile.is_pasture:
                    if self._any_worker_has("COW") or shed.get("COW", 0) > 0:
                        tasks.append(
                            {"a": "PLACE", "x": x, "y": y, "p": P_COW_ENTRY, "item": "COW"}
                        )
                    elif self._any_worker_has("SHEEP") or shed.get("SHEEP", 0) > 0:
                        tasks.append(
                            {"a": "PLACE", "x": x, "y": y, "p": P_COW_ENTRY, "item": "SHEEP"}
                        )

            # ---- ANIMAL ----
            elif tile.has_animal:
                if tile.is_coop:
                    n_coops += 1

                if not tile.fed_today:
                    any_animal_unfed = True
                    p = P_FEED_CRIT if tile.consecutive_unfed >= 1 else P_FEED
                    tasks.append({"a": "FEED", "x": x, "y": y, "p": p})

                if not tile.cared_today:
                    tasks.append({"a": "CARE", "x": x, "y": y, "p": P_CARE})

                if tile.yield_units > 0:
                    ad = ANIMAL_DATA.get(tile.animal_type, {})
                    p = (
                        P_HARVEST_FULL
                        if tile.yield_units >= ad.get("max_held", 4) - 1
                        else P_ANIMAL_HARVEST
                    )
                    tasks.append({"a": "HARVEST", "x": x, "y": y, "p": p})

                if ENABLE_FERTILIZER_COLLECTION and tile.fertilizer_available:
                    tasks.append({"a": "COLLECT_FERTILIZER", "x": x, "y": y, "p": P_COLLECT_FERT})

        # ---- SHED TASKS ----
        # Pick up goose from shed to place
        if ENABLE_GOOSE_BRANCH and shed.get("GOOSE", 0) > 0:
            for sx, sy in SHED_ADJACENT:
                if s.tile_at(sx, sy) != "LOCKED":
                    tasks.append({"a": "PICKUP", "x": sx, "y": sy,
                                 "p": P_PICKUP_GOOSE, "item": "GOOSE", "amount": 1})
                    break

        if cow_target > 0 and shed.get("COW", 0) > 0:
            for sx, sy in SHED_ADJACENT:
                if s.tile_at(sx, sy) != "LOCKED":
                    tasks.append({"a": "PICKUP", "x": sx, "y": sy,
                                 "p": P_COW_ENTRY, "item": "COW", "amount": 1})
                    break

        if sheep_target > 0 and shed.get("SHEEP", 0) > 0:
            for sx, sy in SHED_ADJACENT:
                if s.tile_at(sx, sy) != "LOCKED":
                    tasks.append({"a": "PICKUP", "x": sx, "y": sy,
                                 "p": P_COW_ENTRY, "item": "SHEEP", "amount": 1})
                    break

        # Pick up wheat for feeding
        if total_animals > 0 and shed.get("WHEAT", 0) > 0:
            # Higher priority if animals are unfed
            p = P_PICKUP_WHEAT + (200 if any_animal_unfed else 0)
            for sx, sy in SHED_ADJACENT:
                if s.tile_at(sx, sy) != "LOCKED":
                    tasks.append({"a": "PICKUP", "x": sx, "y": sy,
                                 "p": p, "item": "WHEAT",
                                 "amount": min(total_animals + 2, shed.get("WHEAT", 0))})
                    break

        # Pick up fertilizer from shed
        if (ENABLE_FERTILIZER_APPLICATION and shed.get("FERTILIZER", 0) > 0 and
            sum(s.count_plants().values()) > 0):
            for sx, sy in SHED_ADJACENT:
                if s.tile_at(sx, sy) != "LOCKED":
                    tasks.append({"a": "PICKUP", "x": sx, "y": sy,
                                 "p": P_COLLECT_FERT - 50, "item": "FERTILIZER",
                                 "amount": min(3, shed.get("FERTILIZER", 0))})
                    break

        return tasks

    # ==============================================================
    # WORKER ASSIGNMENT
    # ==============================================================
    def _assign(self, workers, tasks, days_left):
        if OPTIMAL_GLOBAL_ASSIGNMENT:
            return self._assign_optimal_global(workers, tasks, days_left)
        if GLOBAL_GREEDY_ASSIGNMENT:
            return self._assign_global(workers, tasks, days_left)

        actions = []
        available = list(tasks)
        virtual_seeds = sum(self.state.seeds.values())
        s = self.state

        # Choose target crop
        if s.day <= 2:
            target_crop = "WHEAT"
        else:
            target_crop = self.eco.best_crop_for_days(days_left) or "WHEAT"

        for widx, (wx, wy) in enumerate(workers):
            best = None
            best_score = -9999
            has_wheat = s.worker_has(widx, "WHEAT")
            has_fert = s.worker_has(widx, "FERTILIZER")

            for task in available:
                act = task["a"]

                # Skip impossible
                if act == "PLANT" and virtual_seeds <= 0:
                    continue
                if act == "FEED" and has_wheat <= 0:
                    continue  # can't feed without wheat
                if act == "FERTILIZE" and has_fert <= 0:
                    continue
                if act == "PLACE":
                    item = task.get("item", "GOOSE")
                    if s.worker_has(widx, item) <= 0:
                        continue
                if act == "PICKUP" and s.inventory(task.get("item", "WHEAT")) <= 0:
                    continue

                dist = abs(wx - task["x"]) + abs(wy - task["y"])
                score = task["p"] - dist * TASK_DISTANCE_PENALTY

                # Big bonus for being on target
                if dist == 0:
                    score += TASK_ON_TARGET_BONUS

                if score > best_score:
                    best_score = score
                    best = task

            if best:
                available.remove(best)
                tx, ty = best["x"], best["y"]
                act = best["a"]

                if act == "PLANT":
                    virtual_seeds -= 1

                if wx == tx and wy == ty:
                    actions.append(self._exec(best, target_crop))
                else:
                    actions.append(self._move(wx, wy, tx, ty))
            else:
                actions.append(["PASS"])

        return actions

    def _assign_global(self, workers, tasks, days_left):
        """Greedily select the best remaining worker-task pair globally."""
        available = list(tasks)
        remaining_workers = list(range(len(workers)))
        assignments = [["PASS"] for _ in workers]
        selected_tasks = []
        virtual_seeds = sum(self.state.seeds.values())
        s = self.state

        if s.day <= 2:
            target_crop = "WHEAT"
        else:
            target_crop = self.eco.best_crop_for_days(days_left) or "WHEAT"

        while remaining_workers and available:
            best_worker = None
            best_task = None
            best_score = -9999

            for widx in remaining_workers:
                wx, wy = workers[widx]
                has_wheat = s.worker_has(widx, "WHEAT")
                has_fert = s.worker_has(widx, "FERTILIZER")
                for task in available:
                    act = task["a"]
                    if act == "PLANT" and virtual_seeds <= 0:
                        continue
                    if act == "FEED" and has_wheat <= 0:
                        continue
                    if act == "FERTILIZE" and has_fert <= 0:
                        continue
                    if act == "PLACE":
                        item = task.get("item", "GOOSE")
                        if s.worker_has(widx, item) <= 0:
                            continue
                    if (
                        act == "PICKUP"
                        and s.inventory(task.get("item", "WHEAT")) <= 0
                    ):
                        continue

                    dist = abs(wx - task["x"]) + abs(wy - task["y"])
                    score = task["p"] - dist * TASK_DISTANCE_PENALTY
                    if dist == 0:
                        score += TASK_ON_TARGET_BONUS
                    if score > best_score:
                        best_score = score
                        best_worker = widx
                        best_task = task

            if best_worker is None:
                break

            remaining_workers.remove(best_worker)
            available.remove(best_task)
            selected_tasks.append(best_task)
            wx, wy = workers[best_worker]
            tx, ty = best_task["x"], best_task["y"]
            if best_task["a"] == "PLANT":
                virtual_seeds -= 1
            if wx == tx and wy == ty:
                assignments[best_worker] = self._exec(best_task, target_crop)
            else:
                assignments[best_worker] = self._move(wx, wy, tx, ty)

        if REOPTIMIZE_SELECTED_TASK_WORKERS and selected_tasks:
            return self._reassign_selected_tasks(
                workers, selected_tasks, target_crop, assignments
            )
        return assignments

    def _reassign_selected_tasks(
        self, workers, selected_tasks, target_crop, fallback
    ):
        """Optimize workers for V19's already-selected task portfolio."""
        s = self.state

        def valid(widx, task):
            act = task["a"]
            if act == "FEED" and s.worker_has(widx, "WHEAT") <= 0:
                return False
            if act == "FERTILIZE" and s.worker_has(widx, "FERTILIZER") <= 0:
                return False
            if act == "PLACE":
                item = task.get("item", "GOOSE")
                if s.worker_has(widx, item) <= 0:
                    return False
            if (
                act == "PICKUP"
                and s.inventory(task.get("item", "WHEAT")) <= 0
            ):
                return False
            return True

        def score(widx, task):
            wx, wy = workers[widx]
            dist = abs(wx - task["x"]) + abs(wy - task["y"])
            value = task["p"] - dist * TASK_DISTANCE_PENALTY
            if dist == 0:
                value += TASK_ON_TARGET_BONUS
            return value

        # worker mask -> (assigned count, total score, worker-task pairs)
        dp = {0: (0, 0, ())}
        for tidx, task in enumerate(selected_tasks):
            next_dp = dict(dp)
            for mask, current in dp.items():
                for widx in range(len(workers)):
                    if mask & (1 << widx) or not valid(widx, task):
                        continue
                    key = mask | (1 << widx)
                    candidate = (
                        current[0] + 1,
                        current[1] + score(widx, task),
                        current[2] + ((widx, tidx),),
                    )
                    incumbent = next_dp.get(key)
                    if incumbent is None or candidate[:2] > incumbent[:2]:
                        next_dp[key] = candidate
            dp = next_dp

        complete = [
            value for value in dp.values()
            if value[0] == len(selected_tasks)
        ]
        if not complete:
            return fallback
        best = max(complete, key=lambda value: value[1])
        assignments = [["PASS"] for _ in workers]
        for widx, tidx in best[2]:
            wx, wy = workers[widx]
            task = selected_tasks[tidx]
            if wx == task["x"] and wy == task["y"]:
                assignments[widx] = self._exec(task, target_crop)
            else:
                assignments[widx] = self._move(
                    wx, wy, task["x"], task["y"]
                )
        return assignments

    def _assign_optimal_global(self, workers, tasks, days_left):
        """Maximize the complete worker-task matching for this turn.

        The promoted global greedy rule optimizes one pair at a time. This
        dynamic program instead maximizes assignment count first and total
        pair score second, while retaining the same task scores and validity
        constraints. Worker counts are small, so a worker-mask DP remains
        cheap even when the board exposes many tasks.
        """
        s = self.state
        plant_limit = min(sum(s.seeds.values()), len(workers))

        if s.day <= 2:
            target_crop = "WHEAT"
        else:
            target_crop = self.eco.best_crop_for_days(days_left) or "WHEAT"

        def valid(widx, task):
            act = task["a"]
            if act == "PLANT" and plant_limit <= 0:
                return False
            if act == "FEED" and s.worker_has(widx, "WHEAT") <= 0:
                return False
            if act == "FERTILIZE" and s.worker_has(widx, "FERTILIZER") <= 0:
                return False
            if act == "PLACE":
                item = task.get("item", "GOOSE")
                if s.worker_has(widx, item) <= 0:
                    return False
            if (
                act == "PICKUP"
                and s.inventory(task.get("item", "WHEAT")) <= 0
            ):
                return False
            return True

        def score(widx, task):
            wx, wy = workers[widx]
            dist = abs(wx - task["x"]) + abs(wy - task["y"])
            value = task["p"] - dist * TASK_DISTANCE_PENALTY
            if dist == 0:
                value += TASK_ON_TARGET_BONUS
            return value

        # (worker mask, plants used) -> (assigned count, score, pairs)
        dp = {(0, 0): (0, 0, ())}
        for tidx, task in enumerate(tasks):
            next_dp = dict(dp)
            plant = 1 if task["a"] == "PLANT" else 0
            for (mask, plants_used), current in dp.items():
                for widx in range(len(workers)):
                    if mask & (1 << widx) or not valid(widx, task):
                        continue
                    new_plants = plants_used + plant
                    if new_plants > plant_limit:
                        continue
                    key = (mask | (1 << widx), new_plants)
                    candidate = (
                        current[0] + 1,
                        current[1] + score(widx, task),
                        current[2] + ((widx, tidx),),
                    )
                    incumbent = next_dp.get(key)
                    if incumbent is None or candidate[:2] > incumbent[:2]:
                        next_dp[key] = candidate
            dp = next_dp

        best = max(dp.values(), key=lambda value: value[:2])
        assignments = [["PASS"] for _ in workers]
        for widx, tidx in best[2]:
            wx, wy = workers[widx]
            task = tasks[tidx]
            if wx == task["x"] and wy == task["y"]:
                assignments[widx] = self._exec(task, target_crop)
            else:
                assignments[widx] = self._move(
                    wx, wy, task["x"], task["y"]
                )
        return assignments

    # ==============================================================
    # EXECUTE
    # ==============================================================
    def _exec(self, task, target_crop):
        act = task["a"]
        if act == "PLANT":
            seed = self._pick_seed(target_crop)
            return ["PLANT", seed] if seed else ["PASS"]
        elif act == "PICKUP":
            return ["PICKUP", task.get("item", "WHEAT"), task.get("amount", 1)]
        elif act == "PLACE":
            return ["PLACE", task.get("item", "GOOSE")]
        elif act in ("WATER", "HARVEST", "DIG", "FEED", "CARE",
                      "COLLECT_FERTILIZER", "BUILD_COOP", "BUILD_PASTURE",
                      "FERTILIZE", "DROP"):
            return [act]
        return ["PASS"]

    def _pick_seed(self, target):
        dl = self.state.days_left
        if target and self.state.seed_count(target) > 0:
            return target
        for c in ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY"):
            if self.state.seed_count(c) > 0 and dl >= CROP_DATA[c]["first"]:
                return c
        for c in CROP_DATA:
            if self.state.seed_count(c) > 0:
                return c
        return None

    def _move(self, ax, ay, tx, ty):
        dx, dy = tx - ax, ty - ay
        if abs(dx) >= abs(dy):
            return ["EAST"] if dx > 0 else ["WEST"]
        return ["SOUTH"] if dy > 0 else ["NORTH"]

    def _any_worker_has(self, item):
        for i in range(len(self.state.worker_inventories)):
            if self.state.worker_has(i, item) > 0:
                return True
        return False

    def _fib(self, n):
        a, b = 1, 1
        for _ in range(n):
            a, b = b, a + b
        return a
