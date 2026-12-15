## Real costs and memory

`O((V + E) log V)` with a heap and stale entries skipped. On road-sized graphs it is too slow per request, so routing services precompute shortcuts or use heuristics such as A*.

## Where it is used

Routing protocols, maps and finding the cheapest path through service or cost graphs.

## A worked example

```python
import heapq

def shortest(graph, start):
    dist = {start: 0}
    heap = [(0, start)]
    while heap:
        d, node = heapq.heappop(heap)
        if d > dist[node]:
            continue                      # out-of-date entry
        for nxt, w in graph.get(node, []):
            nd = d + w
            if nd < dist.get(nxt, float("inf")):
                dist[nxt] = nd
                heapq.heappush(heap, (nd, nxt))
    return dist
```

With edges A→B costing 4, A→C costing 1, C→B costing 2 and B→D costing 5: we settle A, then C at 1, which improves B from 4 to 3. B is settled at 3, giving D a distance of 8. The stale entry for B at 4 is skipped when it surfaces.

Why is the closest unsettled vertex final? Any other route to it would have to leave the settled region through a vertex that is at least as far away, and with no negative edges it can only get longer. That is the whole proof, and it is also why a negative edge breaks the algorithm.

Python's heap has no operation to lower a priority, so we push a new entry and ignore old ones. The heap may hold up to E entries, giving O(E log V).

## More variations

Stop as soon as the target is popped if you only need one distance. Keep a parent map to rebuild the route. For “cheapest path with at most k stops”, the state becomes the pair of node and stops used. For the path whose largest edge is smallest, replace the sum with a maximum. A* adds a lower-bound estimate of the remaining distance to the priority, so the search leans towards the goal and visits fewer vertices.

## Common mistakes

- Marking vertices visited when pushed, which locks in a distance that may still improve.
- Omitting the stale check, which repeats work.
- Using it with negative edges.
- Putting non-comparable objects in the heap with equal distances.
- Using it for unweighted graphs, where a plain queue is simpler and faster.

## What interviewers probe

Expect to compare: breadth-first search for equal weights, Dijkstra for non-negative weights, Bellman–Ford for negative ones at O(V × E), and Floyd–Warshall for all pairs on small graphs at O(V³). Know how a negative cycle is detected: one more round of relaxation still improves something. In systems, routing protocols and map services use these ideas, with heavy preprocessing so queries answer in milliseconds.

## Check yourself

**Can you add a constant to all weights to remove negatives?** No. It penalises paths with more edges, which can change which path is shortest.

## Practice problems

1. **Network delay time.** Run it from the source and take the largest distance; if a node is missing, return −1.
2. **Path with minimum effort** in a grid: the path's cost is its largest step, so combine with `max` instead of `+`.
3. **Cheapest flights within k stops.** Include stops in the state, or run k + 1 rounds of relaxation from a copy of the previous distances.
4. **Path with maximum probability.** Multiply and use a max-heap, which works because probabilities never exceed 1.
5. **Swim in rising water.** Again a minimum of maximums.
6. **Number of shortest paths.** Keep a count beside each distance, resetting it on an improvement and adding on a tie.

Each variant changes how a path's cost is combined. The algorithm stays valid as long as extending a path never makes it better, which is what non-negative weights guarantee for sums.

Test a source with no edges, unreachable targets, parallel edges with different weights and zero-weight edges. Trace one case where a node's distance improves after it was first pushed, to see the stale entry being skipped.

Give the cost as O(E log V) with a binary heap, and mention that for a dense graph a plain array scan at O(V²) can be faster.
