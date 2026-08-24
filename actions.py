from dataclasses import dataclass, field


@dataclass(slots=True)
class Action:
    score: float = 0.0

    farmer: list = field(default_factory=lambda: ["PASS"])
    hands: list = field(default_factory=list)
    market: list = field(default_factory=list)

    def to_dict(self):
        return {
            "farmer": self.farmer,
            "hands": self.hands,
            "market": self.market,
        }


class ActionBuilder:

    @staticmethod
    def pass_turn():
        return Action()

    @staticmethod
    def move(direction, score=0):
        return Action(score=score, farmer=[direction])

    @staticmethod
    def harvest(score=0):
        return Action(score=score, farmer=["HARVEST"])

    @staticmethod
    def water(score=0):
        return Action(score=score, farmer=["WATER"])

    @staticmethod
    def plant(crop, score=0):
        return Action(score=score, farmer=["PLANT", crop])

    @staticmethod
    def dig(score=0):
        return Action(score=score, farmer=["DIG"])

    @staticmethod
    def fertilize(score=0):
        return Action(score=score, farmer=["FERTILIZE"])

    @staticmethod
    def feed(score=0):
        return Action(score=score, farmer=["FEED"])

    @staticmethod
    def care(score=0):
        return Action(score=score, farmer=["CARE"])

    @staticmethod
    def collect_fertilizer(score=0):
        return Action(score=score, farmer=["COLLECT_FERTILIZER"])

    @staticmethod
    def build_coop(score=0):
        return Action(score=score, farmer=["BUILD_COOP"])

    @staticmethod
    def build_pasture(score=0):
        return Action(score=score, farmer=["BUILD_PASTURE"])

    @staticmethod
    def place(item, score=0):
        return Action(score=score, farmer=["PLACE", item])

    @staticmethod
    def pickup(item, n=1, score=0):
        return Action(score=score, farmer=["PICKUP", item, n])

    @staticmethod
    def drop(score=0):
        return Action(score=score, farmer=["DROP"])

    # ---- Market actions ----

    @staticmethod
    def buy_seed(crop, amount, score=0):
        a = Action(score=score)
        a.market.append(["BUY_SEED", crop, amount])
        return a

    @staticmethod
    def buy_animal(animal, amount=1, score=0):
        a = Action(score=score)
        a.market.append(["BUY_ANIMAL", animal, amount])
        return a

    @staticmethod
    def buy_product(item, amount=1, score=0):
        a = Action(score=score)
        a.market.append(["BUY_PRODUCT", item, amount])
        return a

    @staticmethod
    def sell(item, amount, score=0):
        a = Action(score=score)
        a.market.append(["SELL", item, amount])
        return a

    @staticmethod
    def buy_land(score=0):
        a = Action(score=score)
        a.market.append(["BUY_LAND"])
        return a

    @staticmethod
    def hire_hand(score=0):
        a = Action(score=score)
        a.market.append(["HIRE"])
        return a

    @staticmethod
    def merge(*actions):
        result = Action()
        for a in actions:
            if a.score > result.score:
                result.score = a.score
            if a.farmer != ["PASS"]:
                result.farmer = a.farmer
            result.market.extend(a.market)
            result.hands.extend(a.hands)
        return result
