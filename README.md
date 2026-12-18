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
python -m unittest discover -s tests
```

The program prints each stage of the method:

1. Kruskal's examination order, with each corridor accepted or rejected.
2. The DFS tree path, and so the protected corridors, for each affordable backup.
3. The greedy rounds and the marginal gain of every option.
4. The ranked list of affordable plans from the exact search.
5. The effect of closing each baseline corridor under each plan.

A summary table follows. The default example costs 12 for the baseline. With
the total budget of 22, greedy selects B–F and A–D to protect 5 of 6 baseline
corridors. Exact selection chooses A–D and D–G to protect 6 of 6. The two plans
both cost 22.

The test command prints one dot per passing test and ends with `OK`. Add `-v`
to list the test names.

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
- `tests/test_portfolio.py` checks the worked example, boundaries, small seeded graphs, and the printed report.
