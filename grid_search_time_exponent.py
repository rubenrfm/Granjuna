"""Economy V3 coarse grid search against the frozen Baseline V1."""

import argparse
import csv
import math
import statistics
import time
from pathlib import Path

from agent import agent
from benchmark import benchmark


TIME_EXPONENTS = (1.50, 1.65, 1.80, 2.00, 2.25, 2.50, 3.00)


def load_reusable_rows(path, seed_start, num_seeds):
    """Load a prior benchmark only if it matches this TRAIN slice exactly."""
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    expected_seeds = set(range(seed_start, seed_start + num_seeds))
    actual_seeds = {int(row["seed"]) for row in rows}
    if actual_seeds != expected_seeds or len(rows) != num_seeds * 2:
        raise ValueError(
            f"No se puede reutilizar {path}: esperaba {num_seeds * 2} "
            f"partidas para seeds {seed_start}-{seed_start + num_seeds - 1}"
        )

    return [
        {
            "seed": int(row["seed"]),
            "margin": float(row["margin"]),
            "result": row["result"],
        }
        for row in rows
    ]


def find_reusable_rows(reuse_dirs, alpha_label, seed_start, num_seeds):
    for reuse_dir in reuse_dirs:
        path = reuse_dir / f"alpha_{alpha_label}.csv"
        if path.is_file():
            return load_reusable_rows(path, seed_start, num_seeds), path
    return None, None


def paired_margins(rows):
    margins_by_seed = {}
    for row in rows:
        margins_by_seed.setdefault(row["seed"], []).append(row["margin"])
    return {
        seed: statistics.mean(seed_margins)
        for seed, seed_margins in sorted(margins_by_seed.items())
    }


def direct_comparison(left_alpha, left_rows, right_alpha, right_rows):
    left = paired_margins(left_rows)
    right = paired_margins(right_rows)
    if left.keys() != right.keys():
        raise ValueError("La comparación directa requiere las mismas seeds")

    left_label = f"{left_alpha:.2f}".replace(".", "p")
    right_label = f"{right_alpha:.2f}".replace(".", "p")
    difference_label = f"difference_{left_label}_minus_{right_label}"
    by_seed = [
        {
            "seed": seed,
            f"paired_margin_{left_label}": left[seed],
            f"paired_margin_{right_label}": right[seed],
            difference_label: left[seed] - right[seed],
        }
        for seed in left
    ]
    differences = [row[difference_label] for row in by_seed]
    mean = statistics.mean(differences)
    standard_deviation = (
        statistics.stdev(differences) if len(differences) > 1 else 0.0
    )
    margin_of_error = 1.96 * standard_deviation / math.sqrt(len(differences))
    summary = {
        "left_alpha": left_alpha,
        "right_alpha": right_alpha,
        "seeds": len(differences),
        "mean_difference": mean,
        "median_difference": statistics.median(differences),
        "ci95_low": mean - margin_of_error,
        "ci95_high": mean + margin_of_error,
        "left_wins": sum(value > 0 for value in differences),
        "right_wins": sum(value < 0 for value in differences),
        "ties": sum(value == 0 for value in differences),
    }
    return by_seed, summary


def save_direct_comparison(output_dir, alphas, rows_by_alpha):
    left_alpha, right_alpha = alphas
    by_seed, summary = direct_comparison(
        left_alpha,
        rows_by_alpha[left_alpha],
        right_alpha,
        rows_by_alpha[right_alpha],
    )
    by_seed_path = output_dir / "direct_comparison_by_seed.csv"
    with by_seed_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(by_seed[0]))
        writer.writeheader()
        writer.writerows(by_seed)
    summary_path = output_dir / "direct_comparison_summary.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary))
        writer.writeheader()
        writer.writerow(summary)

    print()
    print("COMPARACION DIRECTA POR SEED")
    print(
        f"D = PM({left_alpha:.2f}) - PM({right_alpha:.2f}): "
        f"mean=${summary['mean_difference']:+,.2f}, "
        f"median=${summary['median_difference']:+,.2f}, "
        f"CI95=[${summary['ci95_low']:+,.2f}, "
        f"${summary['ci95_high']:+,.2f}], "
        f"wins/ties/losses={summary['left_wins']}/"
        f"{summary['ties']}/{summary['right_wins']}"
    )
    print(f"Detalle: {by_seed_path.resolve()}")
    print(f"Resumen: {summary_path.resolve()}")


def summarize(alpha, rows, elapsed_seconds, source="executed"):
    paired = list(paired_margins(rows).values())
    mean = statistics.mean(paired)
    standard_deviation = statistics.stdev(paired) if len(paired) > 1 else 0.0
    standard_error = standard_deviation / math.sqrt(len(paired))
    sorted_margins = sorted(paired)
    trimmed_margins = (
        sorted_margins[1:-1]
        if len(sorted_margins) > 2
        else sorted_margins
    )

    return {
        "time_exponent": alpha,
        "seeds": len(paired),
        "games": len(rows),
        "win_rate": sum(row["result"] == "WIN" for row in rows) / len(rows),
        "paired_margin_mean": mean,
        "paired_trimmed_mean": statistics.mean(trimmed_margins),
        "paired_margin_median": statistics.median(paired),
        "lcb95": mean - 1.96 * standard_error,
        "positive_seeds": sum(margin > 0 for margin in paired),
        "negative_seeds": sum(margin < 0 for margin in paired),
        "neutral_seeds": sum(margin == 0 for margin in paired),
        "elapsed_seconds": elapsed_seconds,
        "source": source,
    }


def print_ranking(results):
    print()
    print("=" * 121)
    print("ECONOMY V3 - GRID RANKING (paired mean descending)")
    print("=" * 121)
    print(
        f"{'rank':>4}  {'alpha':>5}  {'paired mean':>13}  "
        f"{'trimmed mean':>13}  {'median':>10}  {'LCB95':>10}  "
        f"{'+/-/=':>11}  {'winrate':>8}  {'source':>8}  {'time':>8}"
    )
    for rank, result in enumerate(results, start=1):
        signs = (
            f"{result['positive_seeds']}/"
            f"{result['negative_seeds']}/"
            f"{result['neutral_seeds']}"
        )
        print(
            f"{rank:>4}  {result['time_exponent']:>5.2f}  "
            f"${result['paired_margin_mean']:>+12,.2f}  "
            f"${result['paired_trimmed_mean']:>+12,.2f}  "
            f"${result['paired_margin_median']:>+9,.2f}  "
            f"${result['lcb95']:>+9,.2f}  "
            f"{signs:>11}  "
            f"{result['win_rate'] * 100:>7.2f}%  "
            f"{result['source']:>8}  "
            f"{result['elapsed_seconds']:>7.2f}s"
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed-start", type=int, default=1000)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--alphas",
        type=float,
        nargs="+",
        default=TIME_EXPONENTS,
        help="Valores de alpha; por defecto usa el grid superior.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks/economy_v3_grid_upper_train12"),
    )
    parser.add_argument(
        "--reuse-dir",
        type=Path,
        action="append",
        default=[],
        help="Directorio previo con alpha_<valor>.csv reutilizables.",
    )
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    rows_by_alpha = {}

    for alpha in args.alphas:
        if alpha <= 0:
            raise ValueError("Todos los valores de alpha deben ser positivos")
        alpha_label = f"{alpha:.2f}".replace(".", "p")
        rows, reused_path = find_reusable_rows(
            args.reuse_dir,
            alpha_label,
            args.seed_start,
            args.seeds,
        )
        if reused_path is not None:
            print(f"Reutilizando alpha={alpha:.2f}: {reused_path}")
            rows_by_alpha[alpha] = rows
            results.append(summarize(alpha, rows, 0.0, source="reused"))
            continue

        started_at = time.perf_counter()
        rows = benchmark(
            agent_a=agent,
            agent_b="baseline_v1",
            num_seeds=args.seeds,
            csv_filename=args.output_dir / f"alpha_{alpha_label}.csv",
            workers=args.workers,
            telemetry_filename=None,
            seed_start=args.seed_start,
            time_exponent=alpha,
        )
        rows_by_alpha[alpha] = rows
        results.append(summarize(alpha, rows, time.perf_counter() - started_at))

    results.sort(
        key=lambda result: (
            result["paired_margin_mean"],
            result["paired_trimmed_mean"],
            result["paired_margin_median"],
            result["lcb95"],
            result["positive_seeds"],
        ),
        reverse=True,
    )
    print_ranking(results)

    summary_path = args.output_dir / "ranking.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)

    print()
    print(f"Ranking guardado en: {summary_path.resolve()}")
    if len(args.alphas) == 2:
        save_direct_comparison(args.output_dir, args.alphas, rows_by_alpha)


if __name__ == "__main__":
    main()
