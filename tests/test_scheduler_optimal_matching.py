import unittest

import planner
from planner import Planner


class FakeEconomy:
    def best_crop_for_days(self, days_left):
        return "MELON"


class FakeState:
    day = 3
    days_left = 20
    seeds = {}

    def worker_has(self, worker, item):
        return 0

    def inventory(self, item):
        return 0

    def seed_count(self, crop):
        return self.seeds.get(crop, 0)


def make_planner():
    instance = object.__new__(Planner)
    instance.state = FakeState()
    instance.eco = FakeEconomy()
    return instance


class OptimalGlobalAssignmentTests(unittest.TestCase):
    def setUp(self):
        self.old_distance = planner.TASK_DISTANCE_PENALTY
        self.old_bonus = planner.TASK_ON_TARGET_BONUS
        planner.TASK_DISTANCE_PENALTY = 30
        planner.TASK_ON_TARGET_BONUS = 150

    def tearDown(self):
        planner.TASK_DISTANCE_PENALTY = self.old_distance
        planner.TASK_ON_TARGET_BONUS = self.old_bonus

    def test_complete_matching_avoids_greedy_pair_reservation(self):
        instance = make_planner()
        workers = [(0, 0), (2, 0)]
        tasks = [
            {"a": "DIG", "x": 1, "y": 0, "p": 300},
            {"a": "DIG", "x": -1, "y": 0, "p": 299},
        ]

        greedy = instance._assign_global(workers, tasks, 20)
        optimal = instance._assign_optimal_global(workers, tasks, 20)

        self.assertEqual(greedy, [["EAST"], ["WEST"]])
        self.assertEqual(optimal, [["WEST"], ["WEST"]])

    def test_plant_assignments_do_not_exceed_virtual_seed_inventory(self):
        instance = make_planner()
        instance.state.seeds = {"MELON": 1}
        workers = [(0, 0), (2, 0)]
        tasks = [
            {"a": "PLANT", "x": 0, "y": 0, "p": 300},
            {"a": "PLANT", "x": 2, "y": 0, "p": 300},
        ]

        actions = instance._assign_optimal_global(workers, tasks, 20)

        self.assertEqual(sum(action[0] == "PLANT" for action in actions), 1)

    def test_selected_task_reassignment_preserves_tasks_but_improves_mapping(self):
        instance = make_planner()
        workers = [(0, 0), (2, 0)]
        selected_tasks = [
            {"a": "DIG", "x": 1, "y": 0, "p": 300},
            {"a": "DIG", "x": -1, "y": 0, "p": 299},
        ]
        fallback = [["EAST"], ["WEST"]]

        actions = instance._reassign_selected_tasks(
            workers, selected_tasks, "MELON", fallback
        )

        self.assertEqual(actions, [["WEST"], ["WEST"]])


if __name__ == "__main__":
    unittest.main()
