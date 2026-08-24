"""Locate the first crop-ranking divergence between two time exponents."""

import argparse
import csv
import json
from pathlib import Path

import economy
from agent import agent
from baselines import baseline_v1
from simulation import Simulator


def run_candidate(seed, candidate_seat, alpha):
    snapshots = []
    economy.TIME_EXPONENT = alpha
    economy.SCORE_DIAGNOSTIC = snapshots.append
    agents = [agent, baseline_v1.agent]
    if candidate_seat == 1:
        agents.reverse()
    try:
        Simulator().run(agents[0], agents[1], seed=seed)
    finally:
        economy.SCORE_DIAGNOSTIC = None
    return snapshots


def same_decision_point(left, right):
    keys = ("day", "hour", "step", "player", "days_available")
    return all(left[key] == right[key] for key in keys)


def first_divergence(left_log, right_log):
    for index, (left, right) in enumerate(zip(left_log, right_log)):
        if not same_decision_point(left, right) or left["chosen_crop"] != right["chosen_crop"]:
            return index, left, right
    if len(left_log) != len(right_log):
        index = min(len(left_log), len(right_log))
        left = left_log[index] if index < len(left_log) else None
        right = right_log[index] if index < len(right_log) else None
        return index, left, right
    return None


def flatten_record(seed, seat, index, alpha_low, alpha_high, low, high):
    anchor = low or high
    row = {
        "seed": seed,
        "candidate_seat": seat,
        "decision_index": index,
        "day": anchor["day"] if anchor else None,
        "hour": anchor["hour"] if anchor else None,
        "step": anchor["step"] if anchor else None,
        "days_available": anchor["days_available"] if anchor else None,
        "states_match": low is not None and high is not None and low["prices"] == high["prices"],
    }
    for label, alpha, snapshot in (
        ("low", alpha_low, low),
        ("high", alpha_high, high),
    ):
        row[f"alpha_{label}"] = alpha
        row[f"chosen_{label}"] = snapshot["chosen_crop"] if snapshot else None
        for crop in economy.CROP_DATA:
            row[f"price_{label}_{crop.lower()}"] = snapshot["prices"][crop] if snapshot else None
            row[f"score_{label}_{crop.lower()}"] = snapshot["scores"][crop] if snapshot else None
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed-start", type=int, default=1000)
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--alpha-low", type=float, default=2.25)
    parser.add_argument("--alpha-high", type=float, default=2.50)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/economy_v3_precipice_diagnostic"),
    )
    args = parser.parse_args()
    if not 3 <= args.seeds <= 5:
        raise ValueError("El diagnóstico debe usar entre 3 y 5 TRAIN seeds")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    records = []
    details = []
    for seed in range(args.seed_start, args.seed_start + args.seeds):
        for seat in (0, 1):
            low_log = run_candidate(seed, seat, args.alpha_low)
            high_log = run_candidate(seed, seat, args.alpha_high)
            divergence = first_divergence(low_log, high_log)
            if divergence is None:
                details.append({
                    "seed": seed,
                    "candidate_seat": seat,
                    "first_divergence": None,
                })
                continue
            index, low, high = divergence
            records.append(
                flatten_record(
                    seed, seat, index, args.alpha_low, args.alpha_high, low, high
                )
            )
            details.append({
                "seed": seed,
                "candidate_seat": seat,
                "decision_index": index,
                f"alpha_{args.alpha_low:.2f}": low,
                f"alpha_{args.alpha_high:.2f}": high,
            })
            print(
                f"seed={seed} seat={seat}: día {records[-1]['day']}, "
                f"hora {records[-1]['hour']}, {low['chosen_crop'] if low else None} "
                f"vs {high['chosen_crop'] if high else None}"
            )

    csv_path = args.output_dir / "first_divergences.csv"
    if records:
        with csv_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    json_path = args.output_dir / "first_divergences.json"
    with json_path.open("w", encoding="utf-8") as file:
        json.dump(details, file, indent=2)
    print(f"CSV: {csv_path.resolve()}")
    print(f"JSON: {json_path.resolve()}")


if __name__ == "__main__":
    main()
