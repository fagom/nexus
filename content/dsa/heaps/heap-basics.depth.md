## Real costs and memory

An array with implicit children, compact and allocation free. Peek is constant; push and pop are logarithmic; building from a list is linear. There is no efficient search or arbitrary removal, so cancelled items are usually marked and skipped.

## Where it is used

Timers, schedulers, priority queues and shortest-path algorithms.

## A worked example

A heap is stored in a plain list. The children of index `i` are at `2i + 1` and `2i + 2`, and the parent is at `(i − 1) // 2`. No pointers are needed because the tree is always filled level by level.

```python
import heapq

h = []
for x in [5, 2, 8, 1]:
    heapq.heappush(h, x)
h[0]                    # 1, the smallest
heapq.heappop(h)        # removes 1; h[0] is now 2
```

Pushing places the item at the end and swaps it upwards while it is smaller than its parent. Popping moves the last item to the root and swaps it down with its smaller child. Both follow one path, so they cost O(log n). Looking at the minimum is O(1).

The only promise is that a parent is not larger than its children. Siblings are in no particular order, so the list is not sorted, and finding an arbitrary value is O(n).

Building a heap from a full list with `heapify` costs O(n), not O(n log n): half the items are leaves that do not move, a quarter move at most one level, and the total adds up to about n.

## Recipes

For a max-heap, push negated numbers. For objects, push a tuple of priority, a running counter and the item; the counter breaks ties and keeps insertion order. To change a priority, push a new entry and mark the old one stale.

## Common mistakes

- Iterating over the heap list expecting order.
- Forgetting to negate again after popping from a max-heap.
- Tuples whose second element cannot be compared.
- Calling `heappop` on an empty list.
- Removing from the middle of the list and breaking the property.

## What interviewers probe

Say what a heap is for: repeatedly taking the most urgent item while new ones arrive. Compare with a sorted list, O(n) insertion, and a balanced tree, which also finds neighbours and removes arbitrary keys. Be ready to implement sift up and sift down on an array, the part people most often get wrong at the boundary where a node has only a left child.

Heapsort sorts in place in O(n log n) worst case but is not stable and tends to be slower than quicksort because it jumps around memory.

Systems use heaps for timers, job schedulers and merging sorted streams.

## Check yourself

**Where can the second smallest be?** At index 1 or 2, the children of the root.

**And the largest?** Among the leaves, in the second half of the list, so finding it is O(n).

## Practice problems

1. **Last stone weight.** A max-heap; pop two, push the difference.
2. **K-th largest in a stream.** A min-heap of size k.
3. **Sort a nearly sorted array,** each item at most k from its place: a heap of k + 1 items.
4. **Minimum cost to join ropes.** Always join the two shortest.
5. **Task scheduler with cooldown.** A max-heap of remaining counts and a queue of tasks waiting to return.
6. **Meeting rooms.** A min-heap of end times.
7. **Implement a heap** with push and pop on your own list.

For the last, write sift down carefully: find the smaller child, check that the right child exists before comparing with it, swap only if the child is smaller than the parent, and continue from the child's index.

The cue for a heap is “repeatedly take the best and put things back”. If you only need the best once, a linear scan is enough; if you need everything in order once, sort.

Test an empty heap, equal priorities and a heap of size two, which is where a missing right child appears. State O(log n) per operation and O(n) to build from a list, and be ready to say why building is linear while n separate pushes are not.

## Before you move on

Write the parent and child index formulas, and check them on a heap of six items.
