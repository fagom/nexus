## Real costs and memory

Linear in vertices plus edges. The visited set is often the memory limit for large graphs, and breadth-first frontiers grow very quickly. Recursive depth-first search overflows on long chains.

## Where it is used

Dependency analysis, reachability for permissions and garbage collection, and friend-of-friend queries, which need a depth limit.
