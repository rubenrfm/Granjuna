"""Inspect V27 animal layout on already-open Holdout seeds."""

import argparse
import statistics

from agent import agent as modular_agent
from baselines.baseline_v27 import agent as baseline_v27_agent
import planner
from simulation import Simulator


SEEDS = (166000, 166001)
SHED = (4, 4)


def animal_positions(observation, player):
    farm = observation["farms"][player]
    positions = []
    for y, row in enumerate(farm["tiles"]):
        for x, tile in enumerate(row):
            if isinstance(tile, dict) and tile.get("animal"):
                positions.append((x, y, tile["animal"]))
    return positions


def distance(position):
    x, y = position[:2]
    return abs(x - SHED[0]) + abs(y - SHED[1])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--near", action="store_true")
    args = parser.parse_args()
    planner.PREFER_NEAR_SHED_PASTURES = args.near
    selected_agent = modular_agent if args.near else baseline_v27_agent
    all_final_distances = []
    for seed in SEEDS:
        env = Simulator(debug=False).run(
            selected_agent, selected_agent, seed=seed
        )
        for player in range(2):
            first_seen = {}
            for step in env.steps:
                observation = step[player].observation
                day = int(observation.get("day", 0))
                hour = int(observation.get("hour", 0))
                for x, y, animal in animal_positions(observation, player):
                    first_seen.setdefault((x, y), (day, hour, animal))
            final = animal_positions(env.steps[-1][player].observation, player)
            distances = sorted(distance(pos) for pos in final)
            all_final_distances.extend(distances)
            print(
                f"seed={seed} player={player} final={sorted(final)} "
                f"distances={distances} mean={statistics.fmean(distances):.2f}"
            )
            print(
                "  first placements: "
                + ", ".join(
                    f"({x},{y}) d{day}h{hour} {animal}"
                    for (x, y), (day, hour, animal) in sorted(
                        first_seen.items(), key=lambda item: item[1][:2]
                    )
                )
            )
    print(
        f"overall final distance: mean={statistics.fmean(all_final_distances):.2f}, "
        f"median={statistics.median(all_final_distances):.2f}, "
        f"range={min(all_final_distances)}..{max(all_final_distances)}"
    )


if __name__ == "__main__":
    main()
