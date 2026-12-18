# Name: Vibhuti Sahdev
# Date: December 17, 2026
# Course: SFWRTECH 4DS3 - Data Structures and Algorithms
# Final Portfolio - Cost and Resilience in a Wildlife Corridor Network
#
# Scores each affordable backup corridor by the baseline corridors on its tree
# path. Compares a greedy choice of up to two backups with an exact search of
# every affordable single backup and pair, counting shared path edges once.

"""Compare greedy backup selection with all affordable choices of up to two."""

from dataclasses import dataclass
from itertools import combinations

from .network import Corridor, minimum_spanning_tree, tree_adjacency, tree_path


@dataclass(frozen=True)
class BackupPlan:
    """Selected crossings, their cost, and the baseline edges they protect."""

    backups: tuple[Corridor, ...] = ()
    protected: frozenset[Corridor] = frozenset()
    cost: int = 0

    def add(self, backup, protected_by_backup):
        # Two backup paths can share tree edges. Their union counts each edge once.
        return BackupPlan(
            tuple(sorted((*self.backups, backup))),
            self.protected | protected_by_backup,
            self.cost + backup.cost,
        )

    def rank(self):
        # More protection first, then lower cost and alphabetical endpoints.
        return (-len(self.protected), self.cost, self.backups)


@dataclass(frozen=True)
class Comparison:
    """Shared baseline and coverage data for both selection methods."""

    baseline: tuple[Corridor, ...]
    baseline_cost: int
    remaining: int
    coverage: dict[Corridor, frozenset[Corridor]]
    greedy_rounds: tuple[BackupPlan, ...]
    exact: BackupPlan

    @property
    def greedy(self):
        """The plan after the last greedy round that improved coverage."""
        return self.greedy_rounds[-1] if self.greedy_rounds else BackupPlan()


def greedy_rounds(coverage, budget):
    """Yield the plan after each round that adds the greatest marginal coverage."""
    plan = BackupPlan()
    for _ in range(2):
        # Every option starts from the same plan, so maximizing the new total
        # is equivalent to maximizing additional coverage in this round.
        possibilities = (
            plan.add(backup, protected)
            for backup, protected in coverage.items()
            if backup not in plan.backups and plan.cost + backup.cost <= budget
        )
        next_plan = min(possibilities, key=BackupPlan.rank, default=plan)
        # Costs are positive, so an extra crossing with zero gain loses the cost tie.
        if len(next_plan.protected) <= len(plan.protected):
            return
        plan = next_plan
        yield plan


def affordable_plans(coverage, budget):
    """Yield every affordable set of one or two backups with its coverage."""
    for size in (1, 2):
        # Combinations visit each unordered pair once without storing all pairs.
        for backups in combinations(coverage, size):
            if sum(edge.cost for edge in backups) > budget:
                continue
            plan = BackupPlan()
            for backup in backups:
                plan = plan.add(backup, coverage[backup])
            yield plan


def exact_backups(coverage, budget):
    """Return the best of the empty plan and every affordable one or two backups."""
    # The empty plan is included so that zero-gain backups are never bought.
    return min((BackupPlan(), *affordable_plans(coverage, budget)), key=BackupPlan.rank)


def compare_plans(network):
    """Build the common baseline and run both backup-selection methods."""
    baseline = minimum_spanning_tree(network)
    baseline_cost = sum(edge.cost for edge in baseline)
    remaining = network.budget - baseline_cost
    if remaining < 0:
        raise ValueError(f"the least-cost connected baseline costs {baseline_cost}")

    baseline_edges = set(baseline)
    adjacency = tree_adjacency(network.habitats, baseline)
    # Both methods can reuse the same DFS results. An individually unaffordable
    # backup cannot be in a feasible pair because every cost is positive.
    coverage = {
        edge: tree_path(adjacency, edge.u, edge.v)
        for edge in network.corridors
        if edge not in baseline_edges and edge.cost <= remaining
    }
    return Comparison(
        baseline,
        baseline_cost,
        remaining,
        coverage,
        tuple(greedy_rounds(coverage, remaining)),
        exact_backups(coverage, remaining),
    )
