## Real costs and memory

Logarithmic updates and constant median, but all values are kept. For huge streams, percentiles come from histograms or sketches, with bounded error and tiny memory.

## Where it is used

Running medians, and matching buyers with sellers in order books.

## A worked example

The median of numbers as they arrive:

```python
import heapq

class Median:
    def __init__(self):
        self.low, self.high = [], []      # low is a max-heap (negated)

    def add(self, x):
        heapq.heappush(self.low, -x)
        heapq.heappush(self.high, -heapq.heappop(self.low))
        if len(self.high) > len(self.low):
            heapq.heappush(self.low, -heapq.heappop(self.high))

    def value(self):
        if len(self.low) > len(self.high):
            return -self.low[0]
        return (-self.low[0] + self.high[0]) / 2
```

Adding 5 gives a median of 5. Adding 2 gives 3.5. Adding 8 gives 5, and adding 1 gives 3.5 again. The lower half lives in one heap and the upper half in the other, and the middle of the data is always at the two tops.

Two rules are kept: everything in `low` is no larger than everything in `high`, and the sizes differ by at most one. Passing each new value through `low` into `high` enforces the first rule without comparisons of your own, and the final move restores the second.

Each add costs O(log n) and reading the median O(1). Keeping a sorted list instead costs O(n) per insertion.

## Other uses

Any split that needs both sides' extremes fits: choosing the most profitable project you can currently afford uses one heap of locked projects ordered by cost and one of unlocked ones ordered by profit.

For a sliding-window median, values must leave as well. Record what should be removed in a dictionary and discard it when it reaches a top, while tracking the true sizes of each half.

## Common mistakes

- Forgetting the negation in one place.
- Letting the sizes drift apart by two.
- Integer division where an average is wanted.
- Reading a top of an empty heap before anything is added.
- Removing lazily but balancing on raw list lengths.

## What interviewers probe

Explain the invariants before the code. Expect the question of an unbounded stream: exact medians need all the data, so at scale people use approximate sketches such as t-digest or fixed histogram buckets, which merge across machines. That is how latency percentiles are computed in monitoring, and it is worth saying, together with the fact that you cannot average percentiles from different servers.

If the values are small integers, a count array gives the median by walking the counts, with constant memory.

## Check yourself

**How would you get the 90th percentile instead?** Keep the size ratio 9 to 1 between the heaps instead of equal halves.

**Which heap holds the median when the count is odd?** Whichever you chose to keep larger; here it is `low`.

## Practice problems

1. **Median of a data stream.** The class above.
2. **Sliding window median.** Add lazy deletion and track each half's true size.
3. **Maximise capital.** Unlock every project you can afford into a max-heap of profits and take the best, up to k times.
4. **Find the right interval** for each interval: the smallest start not before its end. Sorting with binary search also works; compare the two.
5. **Process tasks on servers.** One heap of free servers by weight and one of busy ones by the time they become free.
6. **Seat reservation and smallest free number.** One heap of returned numbers plus a counter of the next unused one.

Problems 3 and 5 share a structure: items wait in one heap until a condition makes them eligible, then move to another that orders them by value. Recognising that is more useful than remembering either solution.

State the invariants first and check them after every operation while testing: sizes differ by at most one, and the largest of the lower half is not above the smallest of the upper. Test insertions in increasing order, decreasing order and all equal, which each push the balancing step in a different direction. Cost is O(log n) per insertion and O(1) per query.

## Before you move on

Add five numbers by hand and write both heaps after each one, checking the sizes and the order between the tops. It takes a minute and removes most doubt about the balancing step.

## In one minute

A max-heap holds the lower half and a min-heap the upper, balanced to within one item.
