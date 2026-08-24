from dataclasses import dataclass


@dataclass(slots=True)
class Tile:
    x: int
    y: int
    data: object

    # ---- Identity ----

    @property
    def empty(self):
        return self.data is None

    @property
    def locked(self):
        return self.data == "LOCKED"

    @property
    def is_plant(self):
        return isinstance(self.data, dict) and self.data.get("kind") == "PLANT"

    @property
    def is_weed(self):
        return isinstance(self.data, dict) and self.data.get("kind") == "WEED"

    @property
    def is_coop(self):
        return isinstance(self.data, dict) and self.data.get("kind") == "COOP"

    @property
    def is_pasture(self):
        return isinstance(self.data, dict) and self.data.get("kind") == "PASTURE"

    @property
    def is_structure(self):
        return self.is_coop or self.is_pasture

    @property
    def has_animal(self):
        return self.is_structure and self.data.get("animal") is not None

    @property
    def is_empty_structure(self):
        return self.is_structure and self.data.get("animal") is None

    # ---- Plant properties ----

    @property
    def crop(self):
        if self.is_plant:
            return self.data.get("crop")
        return None

    @property
    def watered(self):
        if self.is_plant:
            return self.data.get("watered_today", False)
        return False

    @property
    def yield_units(self):
        if self.is_plant or self.has_animal:
            return self.data.get("yield_units", 0)
        return 0

    @property
    def planted_day(self):
        if self.is_plant:
            return self.data.get("planted_day")
        return None

    @property
    def consecutive_unwatered(self):
        if self.is_plant:
            return self.data.get("consecutive_unwatered", 0)
        return 0

    @property
    def fertilized_until_day(self):
        if self.is_plant:
            return self.data.get("fertilized_until_day", -1)
        return -1

    # ---- Animal properties ----

    @property
    def animal_type(self):
        if self.has_animal:
            return self.data.get("animal")
        return None

    @property
    def structure_kind(self):
        if self.is_structure:
            return self.data.get("kind")
        return None

    @property
    def fed_today(self):
        if self.has_animal:
            return self.data.get("fed_today", False)
        return False

    @property
    def cared_today(self):
        if self.has_animal:
            return self.data.get("cared_today", False)
        return False

    @property
    def consecutive_unfed(self):
        if self.has_animal:
            return self.data.get("consecutive_unfed", 0)
        return 0

    @property
    def fertilizer_available(self):
        if self.has_animal:
            return self.data.get("fertilizer_available", False)
        return False

    @property
    def pending_care_bonus(self):
        if self.has_animal:
            return self.data.get("pending_care_bonus", 0)
        return 0

    @property
    def placed_day(self):
        if self.has_animal:
            return self.data.get("placed_day")
        return None

    # ---- Utility ----

    def distance(self, x, y):
        return abs(self.x - x) + abs(self.y - y)


class Board:

    def __init__(self, state):
        self.state = state
        self.tiles_raw = state.tiles
        self.size = state.board_size

    def all_tiles(self):
        for y in range(self.size):
            for x in range(self.size):
                yield Tile(x, y, self.tiles_raw[y][x])

    def empty_tiles(self):
        for tile in self.all_tiles():
            if tile.empty:
                yield tile

    def plants(self):
        for tile in self.all_tiles():
            if tile.is_plant:
                yield tile

    def weeds(self):
        for tile in self.all_tiles():
            if tile.is_weed:
                yield tile

    def structures(self):
        for tile in self.all_tiles():
            if tile.is_structure:
                yield tile

    def animals(self):
        for tile in self.all_tiles():
            if tile.has_animal:
                yield tile

    def empty_structures(self):
        for tile in self.all_tiles():
            if tile.is_empty_structure:
                yield tile

    def crops(self, crop):
        for tile in self.plants():
            if tile.crop == crop:
                yield tile

    def harvestable(self):
        for tile in self.all_tiles():
            if (tile.is_plant or tile.has_animal) and tile.yield_units > 0:
                yield tile

    def needs_water(self):
        for tile in self.plants():
            if not tile.watered:
                yield tile

    def needs_feed(self):
        for tile in self.animals():
            if not tile.fed_today:
                yield tile

    def needs_care(self):
        for tile in self.animals():
            if not tile.cared_today:
                yield tile

    def has_fertilizer(self):
        for tile in self.animals():
            if tile.fertilizer_available:
                yield tile

    def nearest(self, tiles, fx=None, fy=None):
        if fx is None:
            fx, fy = self.state.farmer
        best = None
        best_dist = 10**9
        for tile in tiles:
            d = tile.distance(fx, fy)
            if d < best_dist:
                best_dist = d
                best = tile
        return best
