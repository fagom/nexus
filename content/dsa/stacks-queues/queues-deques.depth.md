## Real costs and memory

Removing from the front of an ordinary array is linear; use a ring buffer or deque. A fixed ring buffer never allocates, which suits latency-sensitive code. Unbounded queues are memory leaks under overload.

## Where it is used

Task queues, network buffers, breadth-first search and sliding-window maximums in monitoring.
