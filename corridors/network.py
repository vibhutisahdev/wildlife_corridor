# Name: Vibhuti Sahdev
# Date: December 17, 2026
# Course: SFWRTECH 4DS3 - Data Structures and Algorithms
# Final Portfolio - Cost and Resilience in a Wildlife Corridor Network
#
# Reads a candidate corridor network from JSON and builds the least-cost
# baseline with Kruskal's algorithm, using a disjoint-set forest with union by
# rank and path compression. An iterative DFS on the baseline tree recovers the
# path that each backup corridor protects.

"""Graph representation, Kruskal's algorithm, and DFS on the baseline tree."""

from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True, order=True)
class Corridor:
    """One undirected corridor, with its endpoints in alphabetical order."""

    u: str
    v: str
    cost: int

    @property
    def label(self):
        return f"{self.u}-{self.v}"


@dataclass(frozen=True)
class Network:
    """The candidate graph and the budget for the baseline and backups."""

    habitats: tuple[str, ...]
    corridors: tuple[Corridor, ...]
    budget: int

    @classmethod
    def from_json(cls, path: Path):
        """Read a simple undirected graph with positive integer edge costs."""
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("the input must be a JSON object")
        habitats = data.get("habitats")
        if not isinstance(habitats, list) or not habitats or any(
            not isinstance(name, str) or not name.strip() for name in habitats
        ):
            raise ValueError("habitats must be a non-empty list of non-empty names")
        names = set(habitats)
        if len(names) != len(habitats):
            raise ValueError("habitat names must be unique")
        budget = data.get("budget")
        if type(budget) is not int or budget < 0:
            raise ValueError("budget must be a nonnegative integer")
        rows = data.get("corridors")
        if not isinstance(rows, list):
            raise ValueError("corridors must be a list of [habitat, habitat, cost] rows")

        corridors = []
        endpoints = set()
        for row in rows:
            if not isinstance(row, list) or len(row) != 3:
                raise ValueError(f"invalid corridor row: {row!r}")
            u, v, cost = row
            if (
                not isinstance(u, str) or not isinstance(v, str)
                or u not in names or v not in names or u == v
            ):
                raise ValueError(f"corridor must join two different named habitats: {row!r}")
            if type(cost) is not int or cost <= 0:
                raise ValueError(f"corridor cost must be a positive integer: {row!r}")
            # A-B and B-A describe the same undirected corridor.
            u, v = sorted((u, v))
            if (u, v) in endpoints:
                raise ValueError(f"duplicate corridor: {u}-{v}")
            endpoints.add((u, v))
            corridors.append(Corridor(u, v, cost))
        return cls(tuple(habitats), tuple(corridors), budget)


class DisjointSets:
    """Track which habitats are already connected as Kruskal adds edges."""

    def __init__(self, habitats):
        self.parent = {habitat: habitat for habitat in habitats}
        self.rank = dict.fromkeys(habitats, 0)

    def find(self, habitat):
        """Find the component root and compress the path used to reach it."""
        root = habitat
        while root != self.parent[root]:
            root = self.parent[root]
        while habitat != root:
            parent = self.parent[habitat]
            self.parent[habitat] = root
            habitat = parent
        return root

    def union(self, u, v):
        """Join two components and report whether the merge happened."""
        root_u, root_v = self.find(u), self.find(v)
        if root_u == root_v:
            return False
        # Attach the lower-rank root under the higher-rank root to keep the trees shallow.
        if self.rank[root_u] < self.rank[root_v]:
            root_u, root_v = root_v, root_u
        self.parent[root_v] = root_u
        if self.rank[root_u] == self.rank[root_v]:
            self.rank[root_u] += 1
        return True


def kruskal_steps(network):
    """Yield each edge Kruskal examines and whether the edge is accepted."""
    components = DisjointSets(network.habitats)
    accepted = 0
    for edge in sorted(network.corridors, key=lambda edge: (edge.cost, edge)):
        # A spanning tree on n vertices has n - 1 edges, so later edges are not needed.
        if accepted == len(network.habitats) - 1:
            return
        # An edge within one component would close a cycle.
        joined = components.union(edge.u, edge.v)
        accepted += joined
        yield edge, joined


def minimum_spanning_tree(network):
    """Return the cheapest spanning tree in Kruskal's acceptance order."""
    tree = tuple(edge for edge, accepted in kruskal_steps(network) if accepted)
    if len(tree) != len(network.habitats) - 1:
        raise ValueError("the candidate corridors cannot connect all habitats")
    return tree


def tree_adjacency(habitats, tree):
    """Store each tree edge in both directions so DFS can start at either end."""
    adjacency = {habitat: [] for habitat in habitats}
    for edge in tree:
        adjacency[edge.u].append((edge.v, edge))
        adjacency[edge.v].append((edge.u, edge))
    return adjacency


def tree_path(adjacency, start, target):
    """Return the edges on the unique start-to-target path as a set."""
    stack = [start]
    # The parent map doubles as the visited set and records how to recover the path.
    parent = {start: None}
    while stack:
        current = stack.pop()
        if current == target:
            break
        for neighbour, edge in adjacency[current]:
            if neighbour not in parent:
                parent[neighbour] = (current, edge)
                stack.append(neighbour)

    edges = set()
    current = target
    # Only the edges on the recovered path belong to the cycle made by the backup.
    while current != start:
        current, edge = parent[current]
        edges.add(edge)
    return frozenset(edges)
