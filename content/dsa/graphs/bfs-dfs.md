## Representations

An **adjacency list** costs O(V + E) space and suits most problems. A matrix costs O(V²) and suits dense graphs. A **grid** is a graph where the neighbours are the four adjacent cells.

## Choosing

| Need | Use |
|---|---|
| shortest path, unweighted | BFS |
| spread from many sources at once | multi-source BFS |
| components, flood fill | either |
| cycle detection, topological order, paths | DFS |

Both visit each node and edge once: **O(V + E)**.

## Traps

Mark a node when you **enqueue** it, not when you dequeue it, or it can be queued many times. Recursive DFS on a large grid can overflow the stack.
