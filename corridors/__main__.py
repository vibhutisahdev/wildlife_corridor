"""Run the example or compare plans for a supplied JSON network."""

import argparse
from dataclasses import replace
from pathlib import Path

from .network import Network
from .planner import BackupPlan, compare_plans


def labels(edges):
    """Display corridors in endpoint order regardless of traversal order."""
    return ", ".join(edge.label for edge in sorted(edges)) or "(none)"


def print_table(headers, rows):
    """Size the terminal columns to the result, including custom habitat names."""
    widths = [max(map(len, column)) for column in zip(headers, *rows)]
    for row in (headers, tuple("-" * width for width in widths), *rows):
        print("  ".join(value.ljust(width) for value, width in zip(row, widths)).rstrip())


def main():
    parser = argparse.ArgumentParser(
        description="Compare affordable wildlife corridor backup plans."
    )
    parser.add_argument(
        "--input",
        type=Path,
        # Resolve the sample relative to the module so the default file travels with it.
        default=Path(__file__).with_name("example.json"),
        help="JSON network (defaults to the included example)",
    )
    parser.add_argument("--budget", type=int, help="override the total budget")
    args = parser.parse_args()

    try:
        network = Network.from_json(args.input)
        if args.budget is not None:
            if args.budget < 0:
                raise ValueError("budget must be a nonnegative integer")
            network = replace(network, budget=args.budget)
        comparison = compare_plans(network)
    except (OSError, ValueError) as error:
        parser.exit(2, f"Cannot plan corridors: {error}\n")

    print(f"Total budget: {network.budget}")
    print("Kruskal acceptance order:", " -> ".join(e.label for e in comparison.baseline))
    print(f"Baseline cost: {comparison.baseline_cost} | Backup budget: {comparison.remaining}\n")
    print("Individually affordable backups")
    print_table(
        ("Backup", "Cost", "Baseline corridors protected"),
        [
            (edge.label, str(edge.cost), labels(protected))
            for edge, protected in sorted(comparison.coverage.items())
        ],
    )
    print()
    # A baseline link outside the coverage union still disconnects the graph if it closes.
    print_table(
        ("Method", "Backups", "Total cost", "Protected", "Still bridges"),
        [
            (
                method,
                labels(plan.backups),
                str(comparison.baseline_cost + plan.cost),
                f"{len(plan.protected)}/{len(comparison.baseline)}",
                labels(set(comparison.baseline) - plan.protected),
            )
            for method, plan in (
                ("Baseline", BackupPlan()),
                ("Greedy", comparison.greedy),
                ("Exact", comparison.exact),
            )
        ],
    )


if __name__ == "__main__":
    main()
