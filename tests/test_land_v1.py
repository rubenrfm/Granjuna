import unittest

import planner
from planner import Planner


class FakeState:
    def __init__(self, quadrants, productive_tiles=0):
        self.num_quadrants = quadrants
        self.productive_tiles = productive_tiles
        self.hands = []
        self.hires_today = 0
        self.seeds = {"WHEAT": 10}
        self.shed = {}
        self.worker_inventories = []

    def count_animals(self):
        return {"GOOSE": 0, "COW": 0, "SHEEP": 0}

    def count_empty_tiles(self):
        return 25

    def count_plants(self):
        return {"WHEAT": self.productive_tiles}

    def count_weeds(self):
        return 0

    def count_empty_structures(self):
        return {"COOP": 0, "PASTURE": 0}


class FirstExpansionMinDayTests(unittest.TestCase):
    def make_planner(self, quadrants, productive_tiles=0):
        instance = object.__new__(Planner)
        instance.state = FakeState(quadrants, productive_tiles)
        instance.market_actions = []
        instance._sell = lambda *args: None
        return instance

    def test_land_defaults_use_promoted_baseline_v10_policy(self):
        self.assertEqual(planner.FIRST_EXPANSION_MIN_DAY, 0)
        self.assertEqual(planner.FIRST_EXPANSION_MIN_PRODUCTIVE_TILES, 26)
        self.assertFalse(planner.ENABLE_THIRD_QUADRANT)

    def test_first_expansion_waits_for_productive_tile_threshold(self):
        original = planner.FIRST_EXPANSION_MIN_PRODUCTIVE_TILES
        try:
            planner.FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = 8

            below = self.make_planner(1, productive_tiles=7)
            below._market(day=0, hour=1, days_left=29, money=2000)
            self.assertNotIn(["BUY_LAND"], below.market_actions)

            ready = self.make_planner(1, productive_tiles=8)
            ready._market(day=0, hour=1, days_left=29, money=2000)
            self.assertIn(["BUY_LAND"], ready.market_actions)
        finally:
            planner.FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = original

    def test_first_expansion_waits_for_configured_day(self):
        original = planner.FIRST_EXPANSION_MIN_DAY
        original_tiles = planner.FIRST_EXPANSION_MIN_PRODUCTIVE_TILES
        try:
            planner.FIRST_EXPANSION_MIN_DAY = 6
            planner.FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = 0
            before = self.make_planner(1)
            before._market(day=5, hour=1, days_left=24, money=2000)
            self.assertNotIn(["BUY_LAND"], before.market_actions)

            ready = self.make_planner(1)
            ready._market(day=6, hour=1, days_left=23, money=2000)
            self.assertIn(["BUY_LAND"], ready.market_actions)
        finally:
            planner.FIRST_EXPANSION_MIN_DAY = original
            planner.FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = original_tiles

    def test_second_expansion_rule_is_unchanged(self):
        original = planner.FIRST_EXPANSION_MIN_DAY
        original_third = planner.ENABLE_THIRD_QUADRANT
        try:
            planner.FIRST_EXPANSION_MIN_DAY = 30
            planner.ENABLE_THIRD_QUADRANT = True
            instance = self.make_planner(2)
            instance._market(day=3, hour=1, days_left=26, money=3000)
            self.assertIn(["BUY_LAND"], instance.market_actions)
        finally:
            planner.FIRST_EXPANSION_MIN_DAY = original
            planner.ENABLE_THIRD_QUADRANT = original_third

    def test_promoted_land_policy_disables_both_expansions(self):
        original = planner.ENABLE_THIRD_QUADRANT
        original_tiles = planner.FIRST_EXPANSION_MIN_PRODUCTIVE_TILES
        try:
            planner.ENABLE_THIRD_QUADRANT = False
            planner.FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = 26

            first = self.make_planner(1)
            first._market(day=0, hour=1, days_left=29, money=3000)
            self.assertNotIn(["BUY_LAND"], first.market_actions)

            third = self.make_planner(2)
            third._market(day=3, hour=1, days_left=26, money=3000)
            self.assertNotIn(["BUY_LAND"], third.market_actions)
        finally:
            planner.ENABLE_THIRD_QUADRANT = original
            planner.FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = original_tiles


if __name__ == "__main__":
    unittest.main()
