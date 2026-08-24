import ast
import unittest
from pathlib import Path

from experiments.economy_v2_models import (
    CROP_DATA,
    crop_tile_days,
    expected_onetime_yield,
)


ROOT = Path(__file__).resolve().parents[1]


def _local_engine_crops():
    """Read CROPS without importing and initializing kaggle_environments."""
    tree = ast.parse((ROOT / "kaggriculture_src.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "CROPS" for target in node.targets)
        ):
            return ast.literal_eval(node.value)
    raise AssertionError("CROPS not found in local kaggriculture_src.py")


def _engine_unfertilized_yield(crop, days_available, crops):
    data = crops[crop]
    if days_available < data["first_yield_day"]:
        return 0

    window_end = data["max_yield_day"]
    window_start = (window_end + 1) // 2
    reachable_waterings = max(
        0,
        min(days_available, window_end) - window_start + 1,
    )
    return min(data["max_yield"], 1 + reachable_waterings)


class ExpectedOnetimeYieldTests(unittest.TestCase):
    def test_wheat_expected_yield(self):
        self.assertEqual(expected_onetime_yield("WHEAT", 0), 0)
        self.assertEqual(expected_onetime_yield("WHEAT", 1), 0)
        self.assertEqual(expected_onetime_yield("WHEAT", 2), 2)
        self.assertEqual(expected_onetime_yield("WHEAT", 3), 3)
        self.assertEqual(expected_onetime_yield("WHEAT", 4), 4)
        self.assertEqual(expected_onetime_yield("WHEAT", 30), 4)

    def test_carrot_expected_yield(self):
        self.assertEqual(expected_onetime_yield("CARROT", 1), 0)
        self.assertEqual(expected_onetime_yield("CARROT", 2), 2)
        self.assertEqual(expected_onetime_yield("CARROT", 3), 3)
        self.assertEqual(expected_onetime_yield("CARROT", 30), 3)

    def test_melon_expected_yield(self):
        self.assertEqual(expected_onetime_yield("MELON", 9), 0)
        self.assertEqual(expected_onetime_yield("MELON", 10), 6)
        self.assertEqual(expected_onetime_yield("MELON", 30), 6)

    def test_matches_local_engine_for_every_one_time_crop_and_horizon(self):
        engine_crops = _local_engine_crops()
        one_time_crops = {
            crop
            for crop, data in engine_crops.items()
            if not data["ongoing"]
        }

        self.assertEqual(one_time_crops, {"WHEAT", "CARROT", "MELON"})
        for crop in one_time_crops:
            with self.subTest(crop=crop):
                self.assertEqual(
                    CROP_DATA[crop]["first"],
                    engine_crops[crop]["first_yield_day"],
                )
                self.assertEqual(
                    CROP_DATA[crop]["water_window_end"],
                    engine_crops[crop]["max_yield_day"],
                )
                for days_available in range(31):
                    self.assertEqual(
                        expected_onetime_yield(crop, days_available),
                        _engine_unfertilized_yield(
                            crop,
                            days_available,
                            engine_crops,
                        ),
                    )


class CropTileDaysTests(unittest.TestCase):
    def test_full_tile_days_include_planting_day(self):
        self.assertEqual(crop_tile_days("WHEAT", 30), 5)
        self.assertEqual(crop_tile_days("CARROT", 30), 4)
        self.assertEqual(crop_tile_days("TOMATO", 30), 12)
        self.assertEqual(crop_tile_days("STRAWBERRY", 30), 17)
        self.assertEqual(crop_tile_days("MELON", 30), 11)

    def test_available_horizon_also_includes_today(self):
        self.assertEqual(crop_tile_days("WHEAT", 2), 3)
        self.assertEqual(crop_tile_days("CARROT", 2), 3)
        self.assertEqual(crop_tile_days("MELON", 10), 11)


if __name__ == "__main__":
    unittest.main()
