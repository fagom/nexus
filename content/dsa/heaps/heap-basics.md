## Costs

| Operation | Cost |
|---|---|
| peek | O(1) |
| push, pop | O(log n) |
| build from n items | O(n) |
| find arbitrary item | O(n) |

## Language notes

Python's `heapq` is a min-heap: negate values for a max-heap, and push tuples `(priority, seq, item)` to break ties. Go requires implementing `heap.Interface`. Java has `PriorityQueue`.

## Removing arbitrary items

Use **lazy deletion**: leave the stale entry and skip it when it surfaces. Dijkstra and schedulers do this.
