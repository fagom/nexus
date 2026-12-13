## Implementations

- **Python:** `collections.deque`; `list.pop(0)` is O(n).
- **Go:** a slice with a head index, or a ring buffer for a bounded queue.
- **Java:** `ArrayDeque`.
- **Two stacks** make a queue with amortised O(1) operations: push onto one, pop from the other, and refill it only when empty.

## Monotonic deque

The front is the current maximum. From the back, remove anything no larger than the newcomer: it is older and smaller, so it can never win. From the front, remove indices that left the window.

## In systems

Queues are everywhere: breadth-first search, task schedulers, and message queues that absorb bursts. A bounded queue gives backpressure.
