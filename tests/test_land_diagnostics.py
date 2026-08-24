import unittest
from types import SimpleNamespace

from benchmark import (
    BASE_RESULT_FIELDS,
    LAND_DIAGNOSTIC_FIELDS,
    cheap_land_diagnostics,
)


def farm(quadrants, productive, money=0):
    tiles = [[{"kind": "PLANT", "crop": "WHEAT"} for _ in range(productive)]]
    return {
        "tiles": tiles,
        "unlocked_quadrants": list(range(quadrants)),
        "money": money,
    }


def player_step(day, farms, action=None):
    return SimpleNamespace(
        observation={"day": day, "farms": farms},
        action=action,
    )


class CheapLandDiagnosticsTests(unittest.TestCase):
    def test_diagnostic_csv_fields_extend_normal_results(self):
        fields = BASE_RESULT_FIELDS + LAND_DIAGNOSTIC_FIELDS
        self.assertIn("margin", fields)
        self.assertIn("third_expansion_day_b", fields)
        self.assertIn("first_expansion_day_a", fields)
        self.assertIn("productive_tiles_before_first_expansion_a", fields)
        self.assertIn("cash_before_first_expansion_a", fields)
        self.assertIn("cash_after_first_expansion_a", fields)
        self.assertIn("peak_productive_tiles_a", fields)
        self.assertIn("move_actions_a", fields)
        self.assertIn("move_actions_b", fields)

    def test_extracts_third_day_peak_tiles_and_moves(self):
        initial_farms = [farm(2, 1), farm(2, 1)]
        final_farms = [farm(2, 2), farm(3, 1)]
        env = SimpleNamespace(
            steps=[
                [
                    player_step(4, initial_farms),
                    player_step(4, initial_farms),
                ],
                [
                    player_step(
                        5,
                        final_farms,
                        {"farmer": ["EAST"], "hands": [["WATER"]]},
                    ),
                    player_step(
                        5,
                        final_farms,
                        {"farmer": ["WEST"], "hands": []},
                    ),
                ],
            ]
        )

        result = cheap_land_diagnostics(env, player_a=0)

        self.assertEqual(result["third_expansion_day_b"], 5)
        self.assertEqual(result["peak_productive_tiles_a"], 2)
        self.assertEqual(result["move_actions_a"], 1)
        self.assertEqual(result["move_actions_b"], 1)
        self.assertIsNone(result["first_expansion_day_a"])

    def test_extracts_state_around_first_expansion(self):
        before = [farm(1, 8, money=3000), farm(2, 1, money=2000)]
        after = [farm(2, 8, money=1900), farm(2, 1, money=2000)]
        env = SimpleNamespace(
            steps=[
                [player_step(4, before), player_step(4, before)],
                [player_step(5, after), player_step(5, after)],
            ]
        )

        result = cheap_land_diagnostics(env, player_a=0)

        self.assertEqual(result["first_expansion_day_a"], 5)
        self.assertEqual(result["productive_tiles_before_first_expansion_a"], 8)
        self.assertEqual(result["cash_before_first_expansion_a"], 3000)
        self.assertEqual(result["cash_after_first_expansion_a"], 1900)


if __name__ == "__main__":
    unittest.main()
