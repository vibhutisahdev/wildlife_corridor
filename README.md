# Wildlife corridor planner

**Author:** Vibhuti Sahdev

Code for the SFWRTECH 4DS3 final portfolio, *Cost and Resilience in a Wildlife
Corridor Network*. The planner builds a minimum-cost spanning tree as the
baseline network, then compares greedy and exact selection of up to two backup
corridors within a total budget. A baseline corridor is protected when its
closure alone leaves every habitat connected. Plans with equal coverage are
ranked by lower cost, then alphabetically by corridor endpoints.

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

A summary table follows. In the default example the baseline costs 12. With a
total budget of 22, greedy selects B–F and A–D and protects 5 of 6 baseline
corridors. Exact selection chooses A–D and D–G and protects 6 of 6. Both plans
cost 22 in total.

The test command prints one dot per passing test and ends with `OK`. Add `-v`
to list the test names.

## Use a different graph

Copy `corridors/example.json`, edit it, and pass its path:

```powershell
python -m corridors --input my_network.json
```

A network lists its habitats, its candidate corridors as `[start, end, cost]`
rows, and a total budget:

```json
{
  "habitats": ["A", "B", "C"],
  "corridors": [
    ["A", "B", 2],
    ["B", "C", 1],
    ["A", "C", 4]
  ],
  "budget": 7
}
```

Habitat names must be unique. Corridors are undirected, join two different
habitats, and have positive integer costs in consistent units, with at most one
row per pair of habitats. The budget is a nonnegative integer. `--budget`
replaces the budget in the file, so `--input` and `--budget` can be combined.
The planner reports an error if the graph is disconnected or the cheapest
baseline exceeds the budget. Run `python -m corridors --help` to list the
options.

## Source layout

- `corridors/network.py`: the graph, disjoint sets, Kruskal's algorithm, and the DFS path routine.
- `corridors/planner.py`: path coverage, and the greedy and exact backup selection.
- `corridors/__main__.py`: reads the input and prints the report.
- `tests/test_portfolio.py`: checks the worked example, boundaries, small seeded graphs, and the printed report.
