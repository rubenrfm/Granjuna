import ast
import unittest
from pathlib import Path

import economy


class TimeExponentTests(unittest.TestCase):
    def test_default_is_baseline_value(self):
        self.assertEqual(economy.TIME_EXPONENT, 2.10)
        self.assertEqual(economy.MELON_SCORE_WEIGHT, 1.0)

    def test_grid_values_are_positive_and_include_baseline(self):
        script = Path(__file__).resolve().parents[1] / "grid_search_time_exponent.py"
        tree = ast.parse(script.read_text(encoding="utf-8"))
        assignment = next(
            node
            for node in tree.body
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "TIME_EXPONENTS"
                for target in node.targets
            )
        )
        time_exponents = ast.literal_eval(assignment.value)

        self.assertEqual(
            time_exponents,
            (1.50, 1.65, 1.80, 2.00, 2.25, 2.50, 3.00),
        )
        self.assertIn(1.5, time_exponents)
        self.assertTrue(all(alpha > 0 for alpha in time_exponents))

    def test_trimmed_mean_discards_one_value_from_each_extreme(self):
        from grid_search_time_exponent import summarize

        rows = []
        paired_margins = (-100.0, 10.0, 20.0, 1000.0)
        for seed, margin in enumerate(paired_margins):
            for seat in (0, 1):
                rows.append(
                    {
                        "seed": seed,
                        "margin": margin,
                        "result": "WIN" if margin > 0 else "LOSS",
                        "seat_a": seat,
                    }
                )

        result = summarize(1.5, rows, 0.0)
        self.assertEqual(result["paired_trimmed_mean"], 15.0)

    def test_direct_comparison_pairs_the_same_seed(self):
        from grid_search_time_exponent import direct_comparison

        left = [
            {"seed": 1, "margin": 10.0},
            {"seed": 1, "margin": 20.0},
            {"seed": 2, "margin": 4.0},
            {"seed": 2, "margin": 8.0},
        ]
        right = [
            {"seed": 1, "margin": 8.0},
            {"seed": 1, "margin": 12.0},
            {"seed": 2, "margin": 8.0},
            {"seed": 2, "margin": 8.0},
        ]

        by_seed, summary = direct_comparison(2.05, left, 2.10, right)

        self.assertEqual(by_seed[0]["difference_2p05_minus_2p10"], 5.0)
        self.assertEqual(by_seed[1]["difference_2p05_minus_2p10"], -2.0)
        self.assertEqual(summary["mean_difference"], 1.5)
        self.assertEqual(summary["left_wins"], 1)
        self.assertEqual(summary["right_wins"], 1)
        self.assertEqual(summary["ties"], 0)


if __name__ == "__main__":
    unittest.main()
