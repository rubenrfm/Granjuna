from dataclasses import dataclass
from typing import Dict, List, Tuple, Any


SHED_ADJACENT = [(4, 4), (5, 4), (4, 5), (5, 5)]


@dataclass(slots=True)
class GameState:
    raw: dict

    day: int
    hour: int
    step: int
    player: int

    farm: dict
    private: dict
    market: dict
    town: dict

    money: float

    prices: Dict[str, int]
    inventory_map: Dict[str, int]  # market inventory counts
    shed: Dict[str, int]
    seeds: Dict[str, int]

    tiles: List[List[Any]]

    farmer: Tuple[int, int]
    hands: List[Tuple[int, int]]
    worker_inventories: List[Dict[str, int]]

    unlocked_quadrants: List[str]
    hires_today: int
    unlocked_shops: List[str]

    board_size: int

    @classmethod
    def from_obs(cls, obs):
        player = obs["player"]
        farm = obs["farms"][player]
        private = obs.get("private", {})
        market = obs.get("market", {})
        town = obs.get("town", {})
        day = obs["day"]
        hour = obs.get("hour", 0)

        # Parse worker inventories
        raw_inventories = private.get("inventories", [{}])
        worker_inventories = []
        for inv in raw_inventories:
            if isinstance(inv, dict):
                worker_inventories.append(inv)
            else:
                worker_inventories.append({})

        # Parse hands as list of (x,y) tuples
        raw_hands = farm.get("hands", [])
        hands = []
        for h in raw_hands:
            if isinstance(h, (list, tuple)) and len(h) >= 2:
                hands.append((h[0], h[1]))

        return cls(
            raw=obs,
            day=day,
            hour=hour,
            step=day * 24 + hour,
            player=player,
            farm=farm,
            private=private,
            market=market,
            town=town,
            money=farm["money"],
            prices=market.get("prices", {}),
            inventory_map=market.get("inventory", {}),
            shed=private.get("shed", {}),
            seeds=private.get("seeds", {}),
            tiles=farm["tiles"],
            farmer=tuple(farm["farmer"]),
            hands=hands,
            worker_inventories=worker_inventories,
            unlocked_quadrants=farm.get("unlocked_quadrants", ["NW"]),
            hires_today=farm.get("hires_today", 0),
            unlocked_shops=town.get("unlocked_shops", []),
            board_size=len(farm["tiles"]),
        )

    # ---- Position helpers ----

    @property
    def x(self):
        return self.farmer[0]

    @property
    def y(self):
        return self.farmer[1]

    @property
    def days_left(self):
        return 29 - self.day

    @property
    def num_quadrants(self):
        return len(self.unlocked_quadrants)

    # ---- Tile helpers ----

    def tile_at(self, x, y):
        if 0 <= x < self.board_size and 0 <= y < self.board_size:
            return self.tiles[y][x]
        return "LOCKED"

    def is_shed_adjacent(self, x, y):
        return (x, y) in SHED_ADJACENT

    # ---- Inventory helpers ----

    def price(self, item):
        return self.prices.get(item, 0)

    def inventory(self, item):
        """Items in the shed."""
        return self.shed.get(item, 0)

    def total_shed_items(self):
        return sum(self.shed.values())

    def seed_count(self, crop):
        return self.seeds.get(crop, 0)

    def has_seed(self, crop):
        return self.seed_count(crop) > 0

    def can_afford(self, amount):
        return self.money >= amount

    def worker_has(self, worker_idx, item):
        """Check if a worker has an item in their inventory."""
        if worker_idx < len(self.worker_inventories):
            return self.worker_inventories[worker_idx].get(item, 0)
        return 0

    def worker_inventory_count(self, worker_idx):
        """Total items a worker carries."""
        if worker_idx < len(self.worker_inventories):
            return sum(self.worker_inventories[worker_idx].values())
        return 0

    # ---- Animal counting helpers ----

    def count_animals(self):
        """Count animals on the farm by type."""
        counts = {"GOOSE": 0, "COW": 0, "SHEEP": 0}
        for row in self.tiles:
            for t in row:
                if isinstance(t, dict) and t.get("kind") in ("COOP", "PASTURE"):
                    animal = t.get("animal")
                    if animal and animal in counts:
                        counts[animal] += 1
        return counts

    def count_empty_structures(self):
        """Count unoccupied coops/pastures."""
        counts = {"COOP": 0, "PASTURE": 0}
        for row in self.tiles:
            for t in row:
                if isinstance(t, dict) and t.get("kind") in ("COOP", "PASTURE"):
                    if not t.get("animal"):
                        counts[t["kind"]] += 1
        return counts

    def count_plants(self):
        """Count plants by crop type."""
        counts = {}
        for row in self.tiles:
            for t in row:
                if isinstance(t, dict) and t.get("kind") == "PLANT":
                    crop = t.get("crop", "UNKNOWN")
                    counts[crop] = counts.get(crop, 0) + 1
        return counts

    def count_empty_tiles(self):
        """Count empty unlocked tiles."""
        count = 0
        for row in self.tiles:
            for t in row:
                if t is None:
                    count += 1
        return count

    def count_weeds(self):
        count = 0
        for row in self.tiles:
            for t in row:
                if isinstance(t, dict) and t.get("kind") == "WEED":
                    count += 1
        return count
