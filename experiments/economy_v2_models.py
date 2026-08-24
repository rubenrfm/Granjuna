"""Rejected Economy V2B/V2C model helpers retained for reproducible tests."""


CROP_DATA = {
    "WHEAT": {"first": 2, "max_day": 4, "water_window_end": 4, "unfert_max": 4, "ongoing": False},
    "CARROT": {"first": 2, "max_day": 3, "water_window_end": 3, "unfert_max": 3, "ongoing": False},
    "TOMATO": {"first": 8, "max_day": 11, "ongoing": True, "interval": 1, "yields": 4},
    "STRAWBERRY": {"first": 10, "max_day": 16, "ongoing": True, "interval": 2, "yields": 4},
    "MELON": {"first": 10, "max_day": 10, "water_window_end": 12, "unfert_max": 6, "ongoing": False},
}


def expected_onetime_yield(crop, days_available):
    """Expected harvest with optimal watering and no future fertilizer."""
    data = CROP_DATA[crop]
    if data.get("ongoing"):
        raise ValueError(f"{crop} is not a one-time crop")
    if days_available < data["first"]:
        return 0

    window_end = data["water_window_end"]
    window_start = (window_end + 1) // 2
    reachable_waterings = max(
        0,
        min(days_available, window_end) - window_start + 1,
    )
    return min(data["unfert_max"], 1 + reachable_waterings)


def crop_tile_days(crop, days_available):
    """Tile occupancy through the modeled final harvest, counting today."""
    data = CROP_DATA[crop]
    if data.get("ongoing"):
        full_time = (
            data["first"]
            + (data.get("yields", 4) - 1) * data.get("interval", 1)
            + 1
        )
    else:
        full_time = data["max_day"] + 1
    return min(full_time, days_available + 1)
