import unittest

import planner
from planner import Planner


class FakeEconomy:
    def best_crop_for_days(self, days_left):
        return "MELON"


class FakeState:
    def __init__(self, plants=0):
        self.num_quadrants = 2
        self.hands = []
        self.hires_today = 0
        self.seeds = {"WHEAT": 20}
        self.shed = {}
        self.worker_inventories = []
        self.plants = plants

    def count_animals(self):
        return {"GOOSE": 0, "COW": 0, "SHEEP": 0}

    def count_empty_tiles(self):
        return 25

    def count_plants(self):
        return {"WHEAT": self.plants}

    def count_weeds(self):
        return 0

    def count_empty_structures(self):
        return {"COOP": 0, "PASTURE": 0}


def make_planner(plants=0):
    instance = object.__new__(Planner)
    instance.state = FakeState(plants)
    instance.market_actions = []
    instance.eco = FakeEconomy()
    instance._sell = lambda *args: None
    return instance


class EarlyHireFloorTests(unittest.TestCase):
    def test_defaults_use_promoted_worker_v29_policy(self):
        self.assertEqual(planner.EARLY_HIRE_FLOOR, 1)
        self.assertEqual(planner.MELON_PHASE_HIRE_FLOOR, 7)
        self.assertEqual(planner.ANIMAL_PHASE_HIRE_FLOOR, 8)
        self.assertEqual(planner.ANIMAL_PHASE_HIRE_MIN_DAY, 15)
        self.assertEqual(planner.ANIMAL_PHASE_HIRE_MAX_DAY, 27)
        self.assertEqual(planner.COW_SHOCK_HIRE_FLOOR, 1)
        self.assertEqual(planner.FORCED_WHEAT_PURCHASE_LAST_DAY, -1)

    def test_promoted_opening_never_forces_wheat_purchase(self):
        instance = make_planner()
        instance.state.seeds = {
            "WHEAT": 0, "CARROT": 0, "TOMATO": 0,
            "STRAWBERRY": 0, "MELON": 0,
        }
        instance._market(day=0, hour=1, days_left=29, money=3000)
        self.assertIn(["BUY_SEED", "MELON", 3], instance.market_actions)

    def test_floor_applies_only_through_day_five(self):
        original = planner.EARLY_HIRE_FLOOR
        original_melon = planner.MELON_PHASE_HIRE_FLOOR
        try:
            planner.EARLY_HIRE_FLOOR = 4
            planner.MELON_PHASE_HIRE_FLOOR = 1

            early = make_planner()
            early._market(day=5, hour=0, days_left=24, money=3000)
            self.assertEqual(early.market_actions.count(["HIRE"]), 3)

            late = make_planner()
            late._market(day=6, hour=0, days_left=23, money=3000)
            self.assertNotIn(["HIRE"], late.market_actions)
        finally:
            planner.EARLY_HIRE_FLOOR = original
            planner.MELON_PHASE_HIRE_FLOOR = original_melon

    def test_normal_active_tile_formula_is_unchanged(self):
        original = planner.EARLY_HIRE_FLOOR
        try:
            planner.EARLY_HIRE_FLOOR = 1
            instance = make_planner(plants=20)
            instance._market(day=0, hour=0, days_left=29, money=3000)
            self.assertEqual(instance.market_actions.count(["HIRE"]), 3)
        finally:
            planner.EARLY_HIRE_FLOOR = original

    def test_melon_phase_floor_applies_only_days_four_through_eight(self):
        original = planner.MELON_PHASE_HIRE_FLOOR
        try:
            planner.MELON_PHASE_HIRE_FLOOR = 4
            for day in (4, 8):
                active = make_planner()
                active._market(day=day, hour=0, days_left=29 - day, money=3000)
                self.assertEqual(active.market_actions.count(["HIRE"]), 3)

            for day in (3, 9):
                inactive = make_planner()
                inactive._market(
                    day=day,
                    hour=0,
                    days_left=29 - day,
                    money=3000,
                )
                self.assertNotIn(["HIRE"], inactive.market_actions)
        finally:
            planner.MELON_PHASE_HIRE_FLOOR = original

    def test_animal_phase_floor_applies_from_day_fifteen(self):
        original = planner.ANIMAL_PHASE_HIRE_FLOOR
        original_day = planner.ANIMAL_PHASE_HIRE_MIN_DAY
        original_end = planner.ANIMAL_PHASE_HIRE_MAX_DAY
        try:
            planner.ANIMAL_PHASE_HIRE_FLOOR = 5
            planner.ANIMAL_PHASE_HIRE_MIN_DAY = 15
            planner.ANIMAL_PHASE_HIRE_MAX_DAY = 27

            before = make_planner()
            before._market(day=14, hour=0, days_left=15, money=3000)
            self.assertNotIn(["HIRE"], before.market_actions)

            active = make_planner()
            active._market(day=15, hour=0, days_left=14, money=3000)
            self.assertEqual(active.market_actions.count(["HIRE"]), 4)

            after = make_planner()
            after._market(day=28, hour=0, days_left=2, money=3000)
            self.assertNotIn(["HIRE"], after.market_actions)
        finally:
            planner.ANIMAL_PHASE_HIRE_FLOOR = original
            planner.ANIMAL_PHASE_HIRE_MIN_DAY = original_day
            planner.ANIMAL_PHASE_HIRE_MAX_DAY = original_end


if __name__ == "__main__":
    unittest.main()
