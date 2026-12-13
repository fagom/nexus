## Two operations

`find(x)` returns the root of x's set; `union(a, b)` links two roots. With **path compression** and **union by size or rank** the amortised cost is nearly constant.

## When to prefer it over search

When edges **arrive over time** and you must answer connectivity between arrivals. It also detects the edge that closes a cycle and powers Kruskal's minimum spanning tree.

## Limits

It cannot remove edges. For deletions, process the queries offline in reverse.
