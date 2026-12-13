## Kahn's algorithm

1. Count incoming edges.
2. Queue every node with zero.
3. Remove one, output it, decrement its neighbours, queue those that reach zero.

If the output has fewer than V nodes, there is a cycle.

## DFS alternative

Colour nodes white, grey (on the current path), black (done). Meeting a grey node is a cycle. Reverse post-order is a topological order.

## In systems

Build tools, package managers, workflow engines (Airflow DAGs) and spreadsheet recalculation. Everything ready at the same moment can run **in parallel**, and the longest path is the critical path.
