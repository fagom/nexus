## Level loop

Record `size = len(queue)` before the inner loop, then pop exactly that many. Their children form the next level.

## BFS or DFS?

| Need | Use |
|---|---|
| nearest, shallowest, per level | BFS |
| whole-path or subtree results | DFS |
| low memory on a wide tree | DFS |
| low memory on a deep tree | BFS |

BFS memory is the widest level, which is about n/2 at the bottom of a full tree.
