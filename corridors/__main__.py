# Name: Vibhuti Sahdev
# Date: December 17, 2026
# Course: SFWRTECH 4DS3 - Data Structures and Algorithms
# Final Portfolio - Cost and Resilience in a Wildlife Corridor Network
#
# Command-line entry point (python -m corridors). Loads the example or a
# supplied JSON network, optionally overrides the budget, and prints each stage:
# Kruskal's acceptance order, DFS path coverage, the greedy rounds, the ranked
# exact search, and the effect of closing each baseline corridor.

"""Run the example or compare plans for a supplied JSON network."""

import argparse
from collections import deque
from dataclasses import replace
from pathlib import Path

from .network import Network, kruskal_steps, tree_adjacency
from .planner import BackupPlan, affordable_plans, compare_plans

RANKED_PLANS_SHOWN = 8


def labels(edges):
    """Display corridors in endpoint order regardless of traversal order."""
    return ", ".join(edge.label for edge in sorted(edges)) or "(none)"


def print_table(headers, rows):
    """Size the terminal columns to the result, including custom habitat names."""
    widths = [max(map(len, column)) for column in zip(headers, *rows)]
    for row in (headers, tuple("-" * width for width in widths), *rows):
        print("  ".join(value.ljust(width) for value, width in zip(row, widths)).rstrip())


def heading(number, title):
    print(f"\nSTEP {number}  {title}")
    print("=" * 72)


def route(path_edges, start):
    """Order the edges of a tree path as the sequence of habitats it visits."""
    stops, remaining = [start], set(path_edges)
    while remaining:
        edge = next(e for e in remaining if stops[-1] in (e.u, e.v))
        remaining.remove(edge)
        stops.append(edge.v if edge.u == stops[-1] else edge.u)
    return " > ".join(stops)


def cut_off(adjacency, closed):
    """Return the smaller side of the tree when one baseline corridor closes."""
    side, queue = {closed.v}, deque([closed.v])
    while queue:
        for neighbour, edge in adjacency[queue.popleft()]:
            if edge != closed and neighbour not in side:
                side.add(neighbour)
                queue.append(neighbour)
    other = set(adjacency) - side
    smaller = min(side, other, key=lambda habitats: (len(habitats), sorted(habitats)))
    names = sorted(smaller)
    shown = ", ".join(names[:4]) + (f" +{len(names) - 4}" if len(names) > 4 else "")
    return f"cuts off {shown}"


def closure_effect(plan, coverage, closed, adjacency):
    """Describe what the plan does when one baseline corridor closes."""
    detours = [backup for backup in plan.backups if closed in coverage[backup]]
    if detours:
        return "detour via " + labels(detours)
    return cut_off(adjacency, closed)


def show_input(network):
    print("WILDLIFE CORRIDOR PLANNER")
    print("=" * 72)
    print(f"Question: with a total budget of {network.budget}, which backup corridors")
    print("(at most two) protect the most baseline corridors from a single closure?")
    print(f"\nInput: {len(network.habitats)} habitats ({', '.join(network.habitats)}), "
          f"{len(network.corridors)} candidate corridors")


def show_kruskal(network, comparison):
    heading(1, "Baseline network: Kruskal's minimum spanning tree")
    print("Corridors are examined in increasing cost. The disjoint-set forest")
    print("accepts a corridor only when its endpoints are in different components.\n")
    rows, total, examined = [], 0, set()
    for order, (edge, accepted) in enumerate(kruskal_steps(network), start=1):
        examined.add(edge)
        total += edge.cost if accepted else 0
        decision = "accept" if accepted else "reject (would close a cycle)"
        rows.append((str(order), edge.label, str(edge.cost), decision, str(total)))
    print_table(("Order", "Corridor", "Cost", "Decision", "Running cost"), rows)
    unexamined = set(network.corridors) - examined
    if unexamined:
        print(f"\nTree complete after {len(comparison.baseline)} edges; not examined: "
              f"{labels(unexamined)}")
    print(f"Baseline cost: {comparison.baseline_cost}.  Every baseline corridor is "
          "a bridge:\nclosing any one of them disconnects the network.")


def show_coverage(network, comparison):
    heading(2, "Backup coverage: DFS path in the baseline tree")
    print(f"Backup budget = {network.budget} - {comparison.baseline_cost} "
          f"= {comparison.remaining}.")
    print("A backup u-v forms a cycle with the tree path from u to v, so it protects")
    print("every baseline corridor on that path.\n")
    if comparison.coverage:
        print_table(
            ("Backup", "Cost", "Tree path (DFS)", "Protects"),
            [
                (edge.label, str(edge.cost), route(path, edge.u),
                 f"{len(path)}: {labels(path)}")
                for edge, path in sorted(comparison.coverage.items())
            ],
        )
    else:
        print("No backup corridor fits within the backup budget.")
    too_expensive = (
        set(network.corridors) - set(comparison.baseline) - set(comparison.coverage)
    )
    if too_expensive:
        print(f"\nOver the backup budget: {labels(too_expensive)}")


def show_greedy(comparison):
    heading(3, "Greedy selection: largest marginal gain, at most two rounds")
    plan = BackupPlan()
    for number in (1, 2):
        # Recompute each option's gain against the plan chosen so far.
        options = [
            (backup, len(plan.protected | path) - len(plan.protected))
            for backup, path in sorted(comparison.coverage.items())
            if backup not in plan.backups and plan.cost + backup.cost <= comparison.remaining
        ]
        listed = ", ".join(f"{backup.label} +{gain}" for backup, gain in options) or "none"
        print(f"Round {number}: options {listed}")
        if number > len(comparison.greedy_rounds):
            print("         no affordable backup adds coverage, so greedy stops.")
            break
        chosen_plan = comparison.greedy_rounds[number - 1]
        (chosen,) = set(chosen_plan.backups) - set(plan.backups)
        gain = len(chosen_plan.protected) - len(plan.protected)
        ties = sum(1 for _, option_gain in options if option_gain == gain)
        note = "  (tie: lower cost, then alphabetical)" if ties > 1 else ""
        print(f"         choose {chosen.label} (+{gain}){note}")
        plan = chosen_plan
    print(f"Greedy result: {labels(plan.backups)} protects "
          f"{len(plan.protected)} of {len(comparison.baseline)} at backup cost {plan.cost}")


def show_exact(comparison):
    heading(4, "Exact selection: every affordable set of one or two backups")
    plans = sorted(affordable_plans(comparison.coverage, comparison.remaining),
                   key=BackupPlan.rank)
    singles = sum(1 for plan in plans if len(plan.backups) == 1)
    pairs = len(plans) - singles
    print(f"Evaluated {len(plans)} affordable plans "
          f"({singles} single, {pairs} {'pair' if pairs == 1 else 'pairs'}).")
    if plans:
        print("Best first:\n")
        print_table(
            ("Rank", "Backups", "Backup cost", "Protected"),
            [
                (str(rank), labels(plan.backups), str(plan.cost),
                 f"{len(plan.protected)}/{len(comparison.baseline)}")
                for rank, plan in enumerate(plans[:RANKED_PLANS_SHOWN], start=1)
            ],
        )
        if len(plans) > RANKED_PLANS_SHOWN:
            print(f"... {len(plans) - RANKED_PLANS_SHOWN} more")
    exact = comparison.exact
    print(f"Exact result: {labels(exact.backups)} protects "
          f"{len(exact.protected)} of {len(comparison.baseline)} at backup cost {exact.cost}")


def show_closures(network, comparison):
    heading(5, "What happens if one baseline corridor closes?")
    adjacency = tree_adjacency(network.habitats, comparison.baseline)
    plans = (
        ("Baseline", BackupPlan()),
        (f"Greedy: {labels(comparison.greedy.backups)}", comparison.greedy),
        (f"Exact: {labels(comparison.exact.backups)}", comparison.exact),
    )
    print_table(
        ("Closed", *(name for name, _ in plans)),
        [
            (closed.label, *(closure_effect(plan, comparison.coverage, closed, adjacency)
                             for _, plan in plans))
            for closed in sorted(comparison.baseline)
        ],
    )


def show_summary(comparison):
    print("\nSUMMARY")
    print("=" * 72)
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
    gap = len(comparison.exact.protected) - len(comparison.greedy.protected)
    if gap:
        noun = "corridor" if gap == 1 else "corridors"
        print(f"\nExact protects {gap} more baseline {noun} than greedy. Greedy keeps")
        print("the best single gain each round and cannot revise an earlier choice.")
    else:
        print("\nGreedy matches the exact optimum for this network and budget.")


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

    show_input(network)
    show_kruskal(network, comparison)
    show_coverage(network, comparison)
    show_greedy(comparison)
    show_exact(comparison)
    show_closures(network, comparison)
    show_summary(comparison)


if __name__ == "__main__":
    main()
