

"""
Economy module — evaluates ROI for crops and animals, accounting for all game
mechanics: feed costs, structure costs, fertilizer bonuses, time-to-yield, and
the dynamic price curve.
"""

# Game constants (from kaggriculture.py)
CROP_DATA = {
    "WHEAT":      {"seed": 10,  "base": 25,  "first": 2, "max_day": 4,  "max_yield": 6, "fert_max": 6, "unfert_max": 4, "ongoing": False},
    "CARROT":     {"seed": 20,  "base": 35,  "first": 2, "max_day": 3,  "max_yield": 4, "fert_max": 4, "unfert_max": 3, "ongoing": False},
    "TOMATO":     {"seed": 50,  "base": 60,  "first": 8, "max_day": 11, "max_yield": 4, "fert_max": 4, "unfert_max": 4, "ongoing": True, "interval": 1, "yields": 4},
    "STRAWBERRY": {"seed": 100, "base": 120, "first": 10,"max_day": 16, "max_yield": 4, "fert_max": 4, "unfert_max": 4, "ongoing": True, "interval": 2, "yields": 4},
    "MELON":      {"seed": 80,  "base": 250, "first": 10,"max_day": 10, "max_yield": 6, "fert_max": 6, "unfert_max": 6, "ongoing": False},
}

ANIMAL_DATA = {
    "GOOSE": {"cost": 300, "structure": "COOP",    "first": 4, "interval": 1, "max_held": 4, "product": "EGG",  "base": 50},
    "COW":   {"cost": 400, "structure": "PASTURE", "first": 8, "interval": 2, "max_held": 6, "product": "MILK", "base": 160},
    "SHEEP": {"cost": 500, "structure": "PASTURE", "first": 6, "interval": 3, "max_held": 6, "product": "WOOL", "base": 200},
}

LAND_PRICES = [1000, 2000, 4000]
TIME_EXPONENT = 2.10
MELON_SCORE_WEIGHT = 1.0
ANIMAL_FEED_WHEAT_SCORE_WEIGHT = 1.60
SCORE_DIAGNOSTIC = None


def _fib(n):
    """Fibonacci for hire costs: fib(0)=1, fib(1)=1, fib(2)=2, ..."""
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return a


class Economy:

    def __init__(self, state):
        self.state = state

    # ===========================================================
    # CROP helpers
    # ===========================================================

    def crop_cost(self, crop):
        return CROP_DATA[crop]["seed"]

    def crop_grow_days(self, crop):
        """Days to first yield."""
        return CROP_DATA[crop]["first"]

    def crop_max_day(self, crop):
        return CROP_DATA[crop]["max_day"]

    def crop_base_price(self, crop):
        return CROP_DATA[crop]["base"]

    def crop_market_price(self, crop):
        return self.state.price(crop)

    def crop_is_ongoing(self, crop):
        return CROP_DATA[crop].get("ongoing", False)

    def crop_max_yield_unfertilized(self, crop):
        return CROP_DATA[crop]["unfert_max"]

    def crop_max_yield_fertilized(self, crop):
        return CROP_DATA[crop]["fert_max"]

    # ===========================================================
    # One-time crop total revenue estimate
    # ===========================================================

    def onetime_crop_revenue(self, crop, days_available, fertilized=False):
        """Estimate total revenue from a one-time crop given days_available to grow."""
        d = CROP_DATA[crop]
        if days_available < d["first"]:
            return 0  # won't even produce first yield

        max_y = d["fert_max"] if fertilized else d["unfert_max"]
        price = self.state.price(crop)
        return max_y * price

    def onetime_crop_profit(self, crop, days_available, fertilized=False):
        return self.onetime_crop_revenue(crop, days_available, fertilized) - CROP_DATA[crop]["seed"]

    # ===========================================================
    # Ongoing crop total revenue estimate
    # ===========================================================

    def ongoing_crop_revenue(self, crop, days_available):
        d = CROP_DATA[crop]
        if days_available < d["first"]:
            return 0
        production_days = days_available - d["first"]
        interval = d.get("interval", 1)
        max_yields = d.get("yields", 4)
        num_yields = min(max_yields, production_days // interval + 1)
        price = self.state.price(crop)
        return num_yields * price

    def ongoing_crop_profit(self, crop, days_available):
        return self.ongoing_crop_revenue(crop, days_available) - CROP_DATA[crop]["seed"]

    # ===========================================================
    # ANIMAL helpers
    # ===========================================================

    def animal_cost(self, animal):
        """Total setup cost: animal purchase only (structure build is free action)."""
        return ANIMAL_DATA[animal]["cost"]

    def animal_product(self, animal):
        return ANIMAL_DATA[animal]["product"]

    def animal_product_price(self, animal):
        product = ANIMAL_DATA[animal]["product"]
        return self.state.price(product)

    def animal_interval(self, animal):
        return ANIMAL_DATA[animal]["interval"]

    def animal_first_yield(self, animal):
        return ANIMAL_DATA[animal]["first"]

    def animal_daily_revenue(self, animal):
        """Revenue per day at current market price, ignoring care bonus."""
        product = ANIMAL_DATA[animal]["product"]
        price = self.state.price(product)
        interval = ANIMAL_DATA[animal]["interval"]
        return price / interval

    def animal_daily_feed_cost(self, animal):
        """Cost of 1 wheat per day as feed."""
        wheat_price = max(self.state.price("WHEAT"), 10)  # seed cost floor
        return wheat_price

    def animal_daily_profit(self, animal):
        """Net daily profit = revenue - feed cost."""
        return self.animal_daily_revenue(animal) - self.animal_daily_feed_cost(animal)

    def animal_total_profit(self, animal, days_available):
        """Total expected profit over remaining days."""
        d = ANIMAL_DATA[animal]
        if days_available < d["first"]:
            return -d["cost"]  # won't produce anything
        production_days = days_available - d["first"]
        num_yields = production_days // d["interval"] + 1
        product_price = self.state.price(d["product"])
        revenue = num_yields * product_price
        feed_cost = days_available * self.animal_daily_feed_cost(animal)
        return revenue - d["cost"] - feed_cost

    def animal_roi_per_day(self, animal, days_available):
        """ROI per day."""
        if days_available <= 0:
            return -999
        return self.animal_total_profit(animal, days_available) / days_available

    # ===========================================================
    # BEST INVESTMENT decision
    # ===========================================================

    def best_crop_for_days(self, days_available):
        """Choose the best crop to plant given days remaining."""
        scores = {crop: None for crop in CROP_DATA}
        if days_available < 2:
            if SCORE_DIAGNOSTIC is not None:
                SCORE_DIAGNOSTIC(self._crop_score_snapshot(days_available, scores, None))
            return None  # nothing can grow

        best = None
        best_roi = -999

        for crop, d in CROP_DATA.items():
            if days_available < d["first"]:
                continue

            if d.get("ongoing"):
                profit = self.ongoing_crop_profit(crop, days_available)
                time = d["first"] + d.get("yields", 4) * d.get("interval", 1)
            else:
                profit = self.onetime_crop_profit(crop, days_available)
                time = d["max_day"]

            time = max(1.0, min(time, days_available))
            roi = profit / (time ** TIME_EXPONENT)
            if crop == "MELON":
                roi *= MELON_SCORE_WEIGHT
            if crop == "WHEAT" and sum(self.state.count_animals().values()) > 0:
                roi *= ANIMAL_FEED_WHEAT_SCORE_WEIGHT
            scores[crop] = roi

            if roi > best_roi:
                best_roi = roi
                best = crop

        if SCORE_DIAGNOSTIC is not None:
            SCORE_DIAGNOSTIC(self._crop_score_snapshot(days_available, scores, best))
        return best

    def _crop_score_snapshot(self, days_available, scores, chosen_crop):
        return {
            "day": self.state.day,
            "hour": self.state.hour,
            "step": self.state.step,
            "player": self.state.player,
            "days_available": days_available,
            "prices": {
                crop: self.state.price(crop)
                for crop in CROP_DATA
            },
            "scores": scores.copy(),
            "chosen_crop": chosen_crop,
        }

    def should_buy_animal(self, animal, days_available):
        """Is this animal worth buying given days remaining?"""
        return self.animal_total_profit(animal, days_available) > 0

    # ===========================================================
    # LAND expansion
    # ===========================================================

    def land_cost(self):
        n_extra = len(self.state.unlocked_quadrants) - 1
        if n_extra >= len(LAND_PRICES):
            return 999999
        return LAND_PRICES[n_extra]

    def should_expand(self, days_available):
        """Worth buying land if we have money and enough days to use it."""
        cost = self.land_cost()
        if cost >= 999999:
            return False
        if not self.state.can_afford(cost + 500):
            return False
        # Need at least 6 days to get ROI from new land
        return days_available >= 6

    # ===========================================================
    # HIRE cost
    # ===========================================================

    def hire_cost(self):
        return _fib(self.state.hires_today)

    def should_hire(self, n_tasks):
        """Hire if there are more tasks than workers and we can afford it."""
        n_workers = 1 + len(self.state.hands)
        if n_tasks <= n_workers:
            return False
        cost = self.hire_cost()
        return self.state.can_afford(cost + 100)  # buffer

    # ===========================================================
    # SELL decision helpers
    # ===========================================================

    def sell_batch_size(self, item):
        """How many to sell at once without crashing the price.
        Premium items (base > 100) have steep above curves, so sell small batches.
        """
        base_prices = {
            "WHEAT": 25, "CARROT": 35, "TOMATO": 60, "STRAWBERRY": 120,
            "MELON": 250, "EGG": 50, "MILK": 160, "WOOL": 200, "FERTILIZER": 100,
        }
        base = base_prices.get(item, 50)
        if base > 100:
            return max(1, min(5, self.state.inventory(item)))
        return min(15, self.state.inventory(item))
