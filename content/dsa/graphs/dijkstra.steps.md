## 1
Edges now have costs, such as A→B 4 and A→C 1. The direct route to B is not the cheapest: A→C→B costs 3. Start with distance 0 for A and infinity for the rest, and keep a min-heap of `(distance, node)` pairs so the closest candidate is always at hand.

## 2
A is settled at 0. Relaxing an edge means asking whether going through this node improves the neighbour's known distance. B improves from infinity to 4 and C to 1, and both are pushed. “Settled” means final, and that claim relies on no edge cost being negative.

## 3
C is the closest unsettled node at 1. It improves B from 4 to 3 and offers E at 8. The old entry for B with 4 is still in the heap. Rather than editing it, skip any popped entry whose distance is larger than the recorded one.

## 4
B settles at 3 and gives D a distance of 4. No path through a node farther away could have beaten B's 3, because it would already cost more than 3 before taking another step. This greedy argument fails with a negative edge; then use Bellman–Ford.

## 5
D settles at 4. It improves E from 8 to 6 and reaches F at 9. An early estimate can be replaced several times before a node is settled, which is why you must not stop the moment your target is first seen, only when it is popped.

## 6
E settles at 6, and its edge to F gives 7, better than 9. With a binary heap the total cost is O(E log V). The stale duplicates in the heap do not change that bound, and the code stays much shorter than with a decrease-key operation.

## 7
F settles at 7 and the heap drains. To print the route, store the previous node whenever a distance improves and walk back from the target. If all costs are equal, plain BFS does the same job in O(V + E) with no heap, so say that first.
