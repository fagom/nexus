## Real costs and memory

A heap of size k uses memory independent of the stream length and costs `O(n log k)`. Across many machines, take more than k from each and merge; taking exactly k can miss items.

## Where it is used

Trending items, slowest queries and nearest neighbours.

## A worked example

The three largest values in a stream:

```python
import heapq

def top_k(stream, k):
    heap = []
    for x in stream:
        if len(heap) < k:
            heapq.heappush(heap, x)
        elif x > heap[0]:
            heapq.heapreplace(heap, x)
    return sorted(heap, reverse=True)
```

For `5, 1, 9, 3, 7, 8` with k = 3, the heap fills with 5, 1, 9. The 3 beats the smallest, 1, and replaces it. The 7 replaces 3, and the 8 replaces 5. The answer is 9, 8, 7.

It looks backwards to use a min-heap for the largest items. The root is the weakest of the current winners, which is the only one a newcomer needs to beat. The cost is O(n log k) with O(k) memory, so it works on a stream that does not fit in memory.

When all the data is in memory and may be reordered, quickselect finds the boundary in O(n) on average: partition around a random pivot and recurse into one side only. Its worst case is O(n²).

For merging, the same structure holds one front item from each of k sorted sources.

## Choosing

| Method | Time | Extra memory | Stream |
|---|---|---|---|
| Sort | O(n log n) | copy | no |
| Heap of size k | O(n log k) | O(k) | yes |
| Quickselect | O(n) average | O(1) | no |

For k close to n, just sort. `heapq.nlargest(k, data)` is the library form.

## Common mistakes

- A max-heap of everything when only k are needed.
- The wrong comparison, keeping the smallest instead.
- `pop` then `push` where `heapreplace` does both in one step.
- Ignoring ties and duplicates in the statement.

## What interviewers probe

Ask whether the data is a stream, whether k is small and whether order among the results matters. The follow-ups are top k frequent, where you count first, and k closest points, where you compare squared distances and skip the square root. At scale, each shard keeps its local top k and a coordinator merges them, which is exact only when each item's score lives on one shard.

## Check yourself

**Why is the heap method preferred for logs?** Memory depends on k, not on the number of lines, so it runs over terabytes.

**How would you support removals from the stream?** A heap cannot remove arbitrary items cheaply; use lazy deletion with a count of expired entries, or a sorted structure.

## Practice problems

1. **K-th largest element.** A heap of size k, then quickselect.
2. **Top k frequent words.** Count, then order by count descending and word ascending; a tuple key with a negated count does both.
3. **K closest points to the origin.** A max-heap of size k on squared distance, negated in Python.
4. **K pairs with the smallest sums** from two sorted arrays. Start with the first row's heads and push the next pair from the same row after each pop.
5. **K closest values to x in a sorted array.** Binary search for the best window start instead of using a heap, O(log n + k).
6. **K-th smallest in a sorted matrix.** A heap of row heads.

Problem 5 is a reminder to use structure in the input before reaching for a general method.

For quickselect, pick the pivot at random and partition into three groups: smaller, equal and larger. The middle group prevents quadratic time when many values are equal.

Test k equal to 1, k equal to n, duplicates at the boundary and k larger than the number of distinct items. State memory as well as time, since for a long stream the difference between O(k) and O(n) is the reason the heap is chosen.

## Before you move on

Explain why the heap holds the k best seen so far after every item: a newcomer either beats the weakest of them and takes its place, or cannot be among the k best of anything that includes them. That short argument is the invariant interviewers want to hear.
