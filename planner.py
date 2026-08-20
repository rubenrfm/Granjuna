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

# Priority tiers
P_FEED_CRIT    = 1200   # Animal about to escape
P_WATER_CRIT   = 1100   # Plant about to die
P_FEED         = 900    # Normal animal feed
P_WATER        = 850    # Normal watering
P_HARVEST_FULL = 800    # Mature crop or full animal storage
P_CARE         = 700    # Animal care
P_HARVEST      = 650    # Available yield
P_COLLECT_FERT = 500    # Animal fertilizer
P_PLACE        = 480    # Place animal from inventory onto structure
P_PICKUP_GOOSE = 470    # Pick up goose from shed to place
P_BUILD_COOP   = 420    # Build new coop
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
        total_animals = sum(animals.values())
        empty = s.count_empty_tiles()
        shed = s.shed
        n_quads = s.num_quadrants
        n_plants = sum(s.count_plants().values())
        budget = money

        # ---- SELL (first, to get income) ----
        self._sell(days_left, hour, total_animals)

        # ---- HIRE (start of day) ----
        if hour == 0 and days_left >= 2:
            n_workers = 1 + len(s.hands)
            # Need 1 worker per ~8 active tiles
            n_active = n_plants + total_animals * 2 + s.count_weeds()
            desired = max(1, min(4, (n_active + 4) // 8 + 1))
            hires_done = s.hires_today
            while n_workers < desired and budget >= self._fib(hires_done) + 50:
                cost = self._fib(hires_done)
                self.market_actions.append(["HIRE"])
                budget -= cost
                hires_done += 1
                n_workers += 1

        # ---- BUY LAND ----
        if n_quads == 1 and days_left >= 15 and budget >= 1500:
            self.market_actions.append(["BUY_LAND"])
            budget -= 1000
        elif n_quads == 2 and days_left >= 12 and budget >= 3000:
            self.market_actions.append(["BUY_LAND"])
            budget -= 2000

        # ---- BUY SEEDS (conservative!) ----
        total_seeds = sum(s.seeds.values())
        # Only buy seeds if we have very few — workers can only plant ~1 per turn
        n_workers = 1 + len(s.hands)
        seeds_needed = max(0, n_workers * 3 - total_seeds)  # ~3 turns worth
        if days_left >= 3 and seeds_needed > 0 and budget >= 200:
            # Early game: wheat. Later: best crop
            if day <= 3:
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
        if days_left >= 8 and empty_coops > goose_in_shed and goose_in_shed < 2:
            to_buy = min(2, empty_coops - goose_in_shed)
            for _ in range(to_buy):
                if budget >= 500:  # goose=300 + buffer
                    self.market_actions.append(["BUY_ANIMAL", "GOOSE", 1])
                    budget -= 300
                    goose_in_shed += 1

        # ---- BUY WHEAT for animal feed ----
        if total_animals > 0:
            wheat_in_shed = shed.get("WHEAT", 0)
            # Also count wheat in worker inventories
            wheat_total = wheat_in_shed
            for i in range(len(s.worker_inventories)):
                wheat_total += s.worker_has(i, "WHEAT")

            wheat_needed = max(0, total_animals * 2 - wheat_total)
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
        periodic = hour % 6 == 0 and total >= 10

        if not (force or periodic):
            return

        for item, count in shed.items():
            if count <= 0:
                continue
            # Don't sell animals
            if item in ("GOOSE", "COW", "SHEEP"):
                continue
            # Reserve wheat for feed
            if item == "WHEAT" and days_left > 1 and total_animals > 0:
                reserve = total_animals * 2
                count = max(0, count - reserve)
            # Reserve a bit of fertilizer
            if item == "FERTILIZER" and days_left > 3:
                count = max(0, count - 3)
            if count > 0:
                self.market_actions.append(["SELL", item, min(count, 15)])

    # ==============================================================
    # TASK GENERATION
    # ==============================================================
    def _make_tasks(self, day, hour, days_left):
        tasks = []
        s = self.state
        shed = s.shed
        animals = s.count_animals()
        n_geese = animals.get("GOOSE", 0)
        total_animals = sum(animals.values())
        n_coops = 0

        # Track if any animals need feeding (affects PICKUP priority)
        any_animal_unfed = False

        for tile in self.board.all_tiles():
            if tile.locked:
                continue
            x, y = tile.x, tile.y

            # ---- EMPTY: plant or build ----
            if tile.empty:
                is_shed_adj = (x, y) in SHED_ADJACENT
                # Build coops (max 4-6, not on shed tiles)
                if (not is_shed_adj and n_coops < 4 and
                    n_geese + shed.get("GOOSE", 0) < 5 and
                    days_left >= 8 and day >= 1):
                    tasks.append({"a": "BUILD_COOP", "x": x, "y": y, "p": P_BUILD_COOP})
                    n_coops += 1  # don't generate too many coop tasks
                elif days_left >= 3 and hour < 23:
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
                if tile.fertilized_until_day < day and shed.get("FERTILIZER", 0) > 0:
                    cd = CROP_DATA.get(crop, {})
                    if not cd.get("ongoing") and age < cd.get("max_day", 99):
                        tasks.append({"a": "FERTILIZE", "x": x, "y": y, "p": P_FERTILIZE})

            # ---- EMPTY STRUCTURE ----
            elif tile.is_empty_structure:
                if tile.is_coop:
                    n_coops += 1
                    # Place goose if we have one in any worker inventory
                    if self._any_worker_has("GOOSE") or shed.get("GOOSE", 0) > 0:
                        tasks.append({"a": "PLACE", "x": x, "y": y, "p": P_PLACE, "item": "GOOSE"})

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
                    p = P_HARVEST_FULL if tile.yield_units >= ad.get("max_held", 4) - 1 else P_HARVEST
                    tasks.append({"a": "HARVEST", "x": x, "y": y, "p": p})

                if tile.fertilizer_available:
                    tasks.append({"a": "COLLECT_FERTILIZER", "x": x, "y": y, "p": P_COLLECT_FERT})

        # ---- SHED TASKS ----
        # Pick up goose from shed to place
        if shed.get("GOOSE", 0) > 0:
            for sx, sy in SHED_ADJACENT:
                if s.tile_at(sx, sy) != "LOCKED":
                    tasks.append({"a": "PICKUP", "x": sx, "y": sy,
                                 "p": P_PICKUP_GOOSE, "item": "GOOSE", "amount": 1})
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
        if shed.get("FERTILIZER", 0) > 0 and sum(s.count_plants().values()) > 0:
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
            has_goose = s.worker_has(widx, "GOOSE")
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
                    if item == "GOOSE" and has_goose <= 0:
                        continue
                if act == "PICKUP" and s.inventory(task.get("item", "WHEAT")) <= 0:
                    continue

                dist = abs(wx - task["x"]) + abs(wy - task["y"])
                score = task["p"] - dist * 10

                # Big bonus for being on target
                if dist == 0:
                    score += 150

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
