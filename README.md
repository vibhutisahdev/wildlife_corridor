# Wildlife corridor planner

The planner builds a minimum-cost spanning tree, then compares greedy and exact
selection of up to two backup corridors. A baseline corridor is protected when
its individual closure leaves every habitat connected. Among equal scores,
the planner prefers the cheaper plan, then sorts by corridor endpoints.

## Run in VS Code

Extract this folder and open it in VS Code. In the integrated terminal, from
the folder containing this README, use Python 3.10 or newer:

```powershell
python -m corridors
python -m corridors --budget 17
python -m unittest discover -s tests -v
```

The default example costs 12 for the baseline. With the total budget of 22,
greedy selects B–F and A–D to protect 5 of 6 baseline corridors. Exact
selection chooses A–D and D–G to protect 6 of 6. The two plans both cost 22.

## Use a different graph

Copy `corridors/example.json`, edit it, and pass its path:

```powershell
python -m corridors --input my_network.json
```

Provide unique habitat names, a total budget as a nonnegative integer, and
corridors as `[start, end, cost]` rows. Corridors are undirected, connect
distinct habitats, and have positive integer costs. Use one row per pair of
habitats. Costs are in consistent units. The planner reports an error if the
graph is disconnected or the cheapest baseline exceeds the total budget.

## Source layout

- `corridors/network.py` holds the graph, disjoint sets, Kruskal, and the DFS path routine.
- `corridors/planner.py` caches path coverage and evaluates the greedy and exact plans.
- `corridors/__main__.py` reads the input and displays the comparison.
- `tests/test_portfolio.py` checks the worked example, boundaries, and small seeded graphs.
