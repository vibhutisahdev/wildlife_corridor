# Name: Vibhuti Sahdev
# Date: December 17, 2026
# Course: SFWRTECH 4DS3 - Data Structures and Algorithms
# Final Portfolio - Cost and Resilience in a Wildlife Corridor Network
#
# Unit tests for the planner. They check the worked example, boundary budgets,
# invalid input, and the printed report. On 120 seeded small graphs, results are
# compared with brute-force spanning trees and an independent BFS closure check.

from collections import deque
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from corridors.network import Corridor, Network
from corridors.planner import compare_plans


PROJECT = Path(__file__).resolve().parents[1]
EXAMPLE = PROJECT / "corridors" / "example.json"


def connected(habitats, corridors):
    """Independent reachability check by BFS, without the planner's path sets."""
    neighbours = {habitat: [] for habitat in habitats}
    for edge in corridors:
        neighbours[edge.u].append(edge.v)
        neighbours[edge.v].append(edge.u)
    found = {habitats[0]}
    queue = deque(found)
    while queue:
        for neighbour in neighbours[queue.popleft()]:
            if neighbour not in found:
                found.add(neighbour)
                queue.append(neighbour)
    return len(found) == len(habitats)


def closure_check(habitats, baseline, backups):
    augmented = set(baseline + backups)
    return frozenset(
        edge for edge in baseline if connected(habitats, augmented - {edge})
    )


class PortfolioTests(unittest.TestCase):
    def setUp(self):
        self.network = Network.from_json(EXAMPLE)

    def test_worked_counterexample(self):
        result = compare_plans(self.network)
        self.assertEqual(result.baseline_cost, 12)
        self.assertEqual([edge.label for edge in result.baseline],
                         ["B-C", "E-F", "A-B", "D-E", "C-D", "F-G"])
        self.assertEqual([edge.label for edge in result.greedy.backups], ["A-D", "B-F"])
        self.assertEqual([edge.label for edge in result.exact.backups], ["A-D", "D-G"])
        self.assertEqual(len(result.greedy.protected), 5)
        self.assertEqual(len(result.exact.protected), 6)
        # Greedy commits to B-F first because it has the largest single gain.
        self.assertEqual(
            [[edge.label for edge in plan.backups] for plan in result.greedy_rounds],
            [["B-F"], ["A-D", "B-F"]],
        )

    def test_command_line_report(self):
        output = subprocess.run(
            [sys.executable, "-m", "corridors"], cwd=PROJECT,
            capture_output=True, text=True, check=True,
        ).stdout
        for expected in ("STEP 1", "STEP 5", "Exact protects 1 more baseline corridor",
                         "F-G     cuts off G        cuts off G           detour via D-G"):
            self.assertIn(expected, output)

    def test_zero_or_one_backup_and_unaffordable_baseline(self):
        self.assertEqual(compare_plans(replace(self.network, budget=12)).exact.backups, ())
        one = compare_plans(replace(self.network, budget=17))
        self.assertEqual([edge.label for edge in one.exact.backups], ["B-F"])
        self.assertEqual(len(one.exact.protected), 4)
        with self.assertRaisesRegex(ValueError, "baseline costs 12"):
            compare_plans(replace(self.network, budget=11))

    def test_disconnected_graph_and_single_habitat(self):
        with self.assertRaisesRegex(ValueError, "cannot connect all habitats"):
            compare_plans(Network(("A", "B"), (), 5))
        trivial = compare_plans(Network(("A",), (), 0))
        self.assertEqual(trivial.baseline, ())
        self.assertEqual(trivial.exact.backups, ())

    def test_reversed_duplicate_corridors_are_rejected(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.json"
            path.write_text(
                '{"habitats":["A","B"],"corridors":[["A","B",3],["B","A",4]],"budget":7}',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate corridor"):
                Network.from_json(path)

    def test_small_graphs_against_independent_closure_and_cost_checks(self):
        random = Random(403)
        for case in range(120):
            habitats = tuple("ABCDEF"[:random.randint(2, 6)])
            pairs = list(zip(habitats, habitats[1:]))
            pairs.extend(
                pair for pair in combinations(habitats, 2)
                if pair not in pairs and random.random() < 0.6
            )
            edges = tuple(Corridor(*pair, random.randint(1, 8)) for pair in pairs)
            # On graphs this small we can enumerate spanning trees to check Kruskal's cost.
            cheapest = min(
                sum(edge.cost for edge in tree)
                for tree in combinations(edges, len(habitats) - 1)
                if connected(habitats, tree)
            )
            budget = cheapest + random.randint(0, 16)
            result = compare_plans(Network(habitats, edges, budget))
            with self.subTest(case=case):
                self.assertEqual(result.baseline_cost, cheapest)
                expected = []
                backups = set(edges) - set(result.baseline)
                # The oracle removes one baseline edge and runs BFS instead of
                # using the implementation's path-coverage rule.
                for count in (0, 1, 2):
                    for choice in combinations(sorted(backups), count):
                        cost = sum(edge.cost for edge in choice)
                        if cost <= budget - cheapest:
                            protected = closure_check(habitats, result.baseline, choice)
                            expected.append((-len(protected), cost, choice))
                self.assertEqual(result.exact.rank(), min(expected))
                for plan in (result.greedy, result.exact):
                    self.assertEqual(
                        plan.protected,
                        closure_check(habitats, result.baseline, plan.backups),
                    )


if __name__ == "__main__":
    unittest.main()
