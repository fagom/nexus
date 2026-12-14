## Choosing

| Need | Use |
|---|---|
| Uniqueness | `HashSet` (`LinkedHashSet` to keep order) |
| Stack or FIFO | `ArrayDeque` |
| Always take the smallest | `PriorityQueue` |
| Sorted keys, ranges, nearest | `TreeMap`, `TreeSet` |
| Producer and consumer threads | `BlockingQueue` |

Sorted collections compare with `compareTo` or a comparator, not `equals`. A comparator that returns 0 makes two elements "the same" to a `TreeSet`.

## Decisions and trade-offs

- A heap is cheaper than keeping a list sorted when you only need the top; for the top k of a stream keep a min-heap of size k.
- A tree costs O(log n) per operation and more memory than a hash; pay it only if you need order.
- `PriorityQueue` cannot efficiently change an element's priority. Insert a new entry and skip stale ones when polled.

## How it fails

- A comparator written as `a - b` overflows for large values; use `Integer.compare`.
- Mutating a field used for ordering leaves the heap or tree inconsistent.
- An unbounded work queue hides overload: latency grows while everything looks "up", until memory runs out.

## In production

A queue is a promise to do work later. Bound it, measure its depth and the age of the oldest item, and decide what happens when it is full: block the producer, drop the oldest, or reject the new request. Priority queues need a plan for starvation, such as ageing low priorities.
