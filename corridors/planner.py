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
    greedy: BackupPlan
    exact: BackupPlan


def greedy_backups(coverage, budget):
    """Choose the affordable backup with the greatest marginal coverage each round."""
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
            break
        plan = next_plan
    return plan


def exact_backups(coverage, budget):
    """Evaluate every affordable set of zero, one, or two backups."""
    empty = BackupPlan()
    best = empty
    for size in (1, 2):
        # Combinations visit each unordered pair once without storing all pairs.
        for backups in combinations(coverage, size):
            if sum(edge.cost for edge in backups) > budget:
                continue
            candidate = empty
            for backup in backups:
                candidate = candidate.add(backup, coverage[backup])
            if candidate.rank() < best.rank():
                best = candidate
    return best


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
        greedy_backups(coverage, remaining),
        exact_backups(coverage, remaining),
    )
