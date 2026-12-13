## Algorithm choice

| Graph | Algorithm | Cost |
|---|---|---|
| unweighted | BFS | O(V+E) |
| weights 0 or 1 | 0-1 BFS with a deque | O(V+E) |
| non-negative | Dijkstra | O((V+E) log V) |
| negative edges, or at most k hops | Bellman-Ford | O(V·E) or O(k·E) |
| all pairs, small V | Floyd-Warshall | O(V³) |

## Why negative edges break Dijkstra

It assumes that once a node is the closest unsettled one, nothing later can improve it. A negative edge can.

## Variations

The "distance" can be any value that only gets worse along a path: the maximum edge (minimum effort path), or a product of probabilities.
