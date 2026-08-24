import unittest

import planner
from planner import Planner


class EmptyTile:
    locked = False
    x = 10
    y = 10
    empty = True
    is_weed = False
    is_plant = False
    is_empty_structure = False
    has_animal = False


class EmptyCoopTile:
    locked = False
    x = 11
    y = 10
    empty = False
    is_weed = False
    is_plant = False
    is_empty_structure = True
    is_coop = True
    has_animal = False


class EmptyPastureTile:
    locked = False
    x = 12
    y = 10
    empty = False
    is_weed = False
    is_plant = False
    is_empty_structure = True
    is_coop = False
    is_pasture = True
    has_animal = False


class CowTile:
    locked = False
    x = 13
    y = 10
    empty = False
    is_weed = False
    is_plant = False
    is_empty_structure = False
    has_animal = True
    is_coop = False
    fed_today = True
    consecutive_unfed = 0
    cared_today = True
    yield_units = 0
    animal_type = "COW"
    fertilizer_available = True


class ProductiveCowTile(CowTile):
    yield_units = 1


class FakeBoard:
    def __init__(self, tiles):
        self.tiles = tiles

    def all_tiles(self):
        return self.tiles


class FakeEconomy:
    def best_crop_for_days(self, days_left):
        return "MELON"


class FakeState:
    day = 1
    hour = 1
    days_left = 20
    money = 1000
    hands = []
    hires_today = 0
    num_quadrants = 3
    worker_inventories = []

    def __init__(self, goose_in_shed=0, empty_coops=2, cow_in_shed=0,
                 sheep_in_shed=0, empty_pastures=0):
        self.shed = {
            "GOOSE": goose_in_shed,
            "COW": cow_in_shed,
            "SHEEP": sheep_in_shed,
            "WHEAT": 0,
            "FERTILIZER": 0,
        }
        self.seeds = {"WHEAT": 20}
        self.empty_coops = empty_coops
        self.empty_pastures = empty_pastures

    def count_animals(self):
        return {"GOOSE": 0, "COW": 0, "SHEEP": 0}

    def count_empty_tiles(self):
        return 20

    def count_plants(self):
        return {
            "WHEAT": 0,
            "CARROT": 0,
            "TOMATO": 0,
            "STRAWBERRY": 0,
            "MELON": 0,
        }

    def count_weeds(self):
        return 0

    def count_empty_structures(self):
        return {"COOP": self.empty_coops, "PASTURE": self.empty_pastures}

    def price(self, item):
        return 20

    def worker_has(self, worker, item):
        if worker < len(self.worker_inventories):
            return self.worker_inventories[worker].get(item, 0)
        return 0

    def tile_at(self, x, y):
        return None


def make_planner(state, tiles=()):
    candidate = Planner.__new__(Planner)
    candidate.state = state
    candidate.board = FakeBoard(list(tiles))
    candidate.eco = FakeEconomy()
    candidate.market_actions = []
    return candidate


class FertilizerCollectionTests(unittest.TestCase):
    def setUp(self):
        self.original = planner.ENABLE_FERTILIZER_COLLECTION

    def tearDown(self):
        planner.ENABLE_FERTILIZER_COLLECTION = self.original

    def test_default_collects_fertilizer(self):
        self.assertTrue(planner.ENABLE_FERTILIZER_COLLECTION)
        state = FakeState()
        candidate = make_planner(state, [CowTile()])
        tasks = candidate._make_tasks(state.day, state.hour, state.days_left)
        collection = [
            task for task in tasks if task["a"] == "COLLECT_FERTILIZER"
        ]
        self.assertEqual(len(collection), 1)
        self.assertEqual(collection[0]["p"], 500)

    def test_disabled_collection_omits_task(self):
        planner.ENABLE_FERTILIZER_COLLECTION = False
        state = FakeState()
        candidate = make_planner(state, [CowTile()])
        tasks = candidate._make_tasks(state.day, state.hour, state.days_left)
        self.assertFalse(any(task["a"] == "COLLECT_FERTILIZER" for task in tasks))


class AnimalHarvestPriorityTests(unittest.TestCase):
    def test_default_normal_animal_harvest_priority(self):
        self.assertEqual(planner.P_ANIMAL_HARVEST, 650)
        state = FakeState()
        candidate = make_planner(state, [ProductiveCowTile()])
        tasks = candidate._make_tasks(state.day, state.hour, state.days_left)
        harvest = [task for task in tasks if task["a"] == "HARVEST"]
        self.assertEqual(len(harvest), 1)
        self.assertEqual(harvest[0]["p"], 650)


class FertilizerSellReserveTests(unittest.TestCase):
    def setUp(self):
        self.original = planner.FERTILIZER_SELL_RESERVE

    def tearDown(self):
        planner.FERTILIZER_SELL_RESERVE = self.original

    def test_promoted_default_sells_all_fertilizer(self):
        self.assertEqual(planner.FERTILIZER_SELL_RESERVE, 0)
        state = FakeState()
        state.shed["FERTILIZER"] = 10
        candidate = make_planner(state)
        candidate._sell(days_left=10, hour=0, total_animals=1)
        self.assertIn(["SELL", "FERTILIZER", 10], candidate.market_actions)

    def test_zero_reserve_sells_all_fertilizer(self):
        planner.FERTILIZER_SELL_RESERVE = 0
        state = FakeState()
        state.shed["FERTILIZER"] = 10
        candidate = make_planner(state)
        candidate._sell(days_left=10, hour=0, total_animals=1)
        self.assertIn(["SELL", "FERTILIZER", 10], candidate.market_actions)


class GooseBranchTests(unittest.TestCase):
    def setUp(self):
        self.original = planner.ENABLE_GOOSE_BRANCH

    def tearDown(self):
        planner.ENABLE_GOOSE_BRANCH = self.original

    def test_default_is_promoted_no_goose_policy(self):
        self.assertFalse(planner.ENABLE_GOOSE_BRANCH)

    def test_disabled_branch_does_not_buy_goose(self):
        state = FakeState(empty_coops=2)
        candidate = make_planner(state)
        planner.ENABLE_GOOSE_BRANCH = False

        candidate._market(state.day, state.hour, state.days_left, state.money)

        self.assertNotIn(["BUY_ANIMAL", "GOOSE", 1], candidate.market_actions)

    def test_disabled_branch_omits_coop_pickup_and_place(self):
        state = FakeState(goose_in_shed=1)
        candidate = make_planner(state, [EmptyTile(), EmptyCoopTile()])
        planner.ENABLE_GOOSE_BRANCH = False

        tasks = candidate._make_tasks(state.day, state.hour, state.days_left)

        self.assertFalse(
            any(
                task["a"] in {"BUILD_COOP", "PLACE"}
                or (task["a"] == "PICKUP" and task.get("item") == "GOOSE")
                for task in tasks
            )
        )

    def test_enabled_branch_keeps_goose_entry_tasks(self):
        state = FakeState(goose_in_shed=1)
        candidate = make_planner(state, [EmptyTile(), EmptyCoopTile()])
        planner.ENABLE_GOOSE_BRANCH = True

        tasks = candidate._make_tasks(state.day, state.hour, state.days_left)
        actions = [task["a"] for task in tasks]

        self.assertIn("BUILD_COOP", actions)
        self.assertIn("PLACE", actions)
        self.assertTrue(
            any(
                task["a"] == "PICKUP" and task.get("item") == "GOOSE"
                for task in tasks
            )
        )


class CowBranchTests(unittest.TestCase):
    def setUp(self):
        self.original = planner.MAX_COWS
        self.original_min_day = planner.COW_BRANCH_MIN_DAY
        self.original_min_days_left = planner.COW_MIN_DAYS_LEFT_TO_BUY
        self.original_priority = planner.P_COW_ENTRY

    def tearDown(self):
        planner.MAX_COWS = self.original
        planner.COW_BRANCH_MIN_DAY = self.original_min_day
        planner.COW_MIN_DAYS_LEFT_TO_BUY = self.original_min_days_left
        planner.P_COW_ENTRY = self.original_priority

    def test_default_uses_promoted_baseline_v28_staged_cow_capacity(self):
        self.assertEqual(planner.MAX_COWS, 16)
        self.assertEqual(planner.EARLY_COW_CAPACITY, 8)
        self.assertEqual(planner.COW_FULL_CAPACITY_DAY, 12)
        self.assertEqual(planner.COW_BRANCH_MIN_DAY, 6)
        self.assertEqual(planner.COW_MIN_DAYS_LEFT_TO_BUY, 9)
        self.assertEqual(planner.P_COW_ENTRY, 1050)

    def test_zero_capacity_reproduces_baseline_v5_without_cows(self):
        state = FakeState(empty_coops=0, empty_pastures=1)
        state.day = 15
        state.days_left = 15
        state.money = 10000
        candidate = make_planner(state)
        planner.MAX_COWS = 0

        candidate._market(state.day, state.hour, state.days_left, state.money)

        self.assertFalse(
            any(action[:2] == ["BUY_ANIMAL", "COW"] for action in candidate.market_actions)
        )

    def test_late_branch_buys_cow_only_when_pasture_is_ready(self):
        state = FakeState(empty_coops=0, empty_pastures=1)
        state.day = 15
        state.days_left = 15
        state.money = 10000
        candidate = make_planner(state)
        planner.MAX_COWS = 1

        candidate._market(state.day, state.hour, state.days_left, state.money)

        self.assertIn(["BUY_ANIMAL", "COW", 1], candidate.market_actions)

    def test_late_branch_builds_picks_up_and_places_cow(self):
        state = FakeState(
            empty_coops=0,
            empty_pastures=0,
            cow_in_shed=1,
        )
        state.day = 15
        state.days_left = 15
        planner.MAX_COWS = 1
        candidate = make_planner(state, [EmptyTile(), EmptyPastureTile()])

        tasks = candidate._make_tasks(state.day, state.hour, state.days_left)

        self.assertTrue(any(task["a"] == "BUILD_PASTURE" for task in tasks))
        self.assertTrue(
            any(task["a"] == "PICKUP" and task.get("item") == "COW" for task in tasks)
        )
        self.assertTrue(
            any(task["a"] == "PLACE" and task.get("item") == "COW" for task in tasks)
        )

    def test_only_cow_carrier_can_claim_place_task(self):
        state = FakeState(empty_coops=0, empty_pastures=1)
        state.day = 16
        state.days_left = 14
        state.worker_inventories = [{}, {"COW": 1}]
        candidate = make_planner(state)
        task = {"a": "PLACE", "x": 0, "y": 2, "p": 480, "item": "COW"}

        actions = candidate._assign([(0, 0), (0, 1)], [task], state.days_left)

        self.assertEqual(actions[0], ["PASS"])
        self.assertEqual(actions[1], ["SOUTH"])


class SheepBranchTests(unittest.TestCase):
    def setUp(self):
        self.original_cows = planner.MAX_COWS
        self.original_sheep = planner.MAX_SHEEP

    def tearDown(self):
        planner.MAX_COWS = self.original_cows
        planner.MAX_SHEEP = self.original_sheep

    def test_default_is_exact_v7_without_sheep(self):
        self.assertEqual(planner.MAX_SHEEP, 0)

    def test_incremental_branch_buys_sheep_for_ready_pasture(self):
        state = FakeState(empty_coops=0, empty_pastures=1)
        state.day = 15
        state.days_left = 15
        state.money = 10000
        candidate = make_planner(state)
        planner.MAX_COWS = 0
        planner.MAX_SHEEP = 1

        candidate._market(state.day, state.hour, state.days_left, state.money)

        self.assertIn(["BUY_ANIMAL", "SHEEP", 1], candidate.market_actions)

    def test_incremental_branch_builds_picks_up_and_places_sheep(self):
        state = FakeState(
            empty_coops=0,
            empty_pastures=0,
            sheep_in_shed=1,
        )
        state.day = 15
        state.days_left = 15
        candidate = make_planner(state, [EmptyTile(), EmptyPastureTile()])
        planner.MAX_COWS = 0
        planner.MAX_SHEEP = 1

        tasks = candidate._make_tasks(state.day, state.hour, state.days_left)

        self.assertTrue(any(task["a"] == "BUILD_PASTURE" for task in tasks))
        self.assertTrue(any(task["a"] == "PICKUP" and task.get("item") == "SHEEP" for task in tasks))
        self.assertTrue(any(task["a"] == "PLACE" and task.get("item") == "SHEEP" for task in tasks))


if __name__ == "__main__":
    unittest.main()
