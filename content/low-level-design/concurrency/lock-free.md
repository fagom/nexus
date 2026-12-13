## Compare-and-swap

`compareAndSet(expected, new)` writes `new` only if the location still holds `expected`, atomically, and reports whether it did. Every lock-free structure is built on it:

```java
int current;
do {
    current = max.get();
    if (value <= current) return;
} while (!max.compareAndSet(current, value));
```

This is optimistic concurrency: assume no conflict, verify, retry. The same idea is a version column in a database or an `If-Match` header on an HTTP update.

## Progress guarantees

- **Blocking**: a stalled lock holder stops everyone.
- **Lock-free**: at any moment some thread completes, though a particular one may retry repeatedly.
- **Wait-free**: every thread completes in a bounded number of steps. Rare and intricate.

Lock-free is about robustness to stalls and about latency tails as much as speed. Under heavy contention, many threads repeat the same work and hammer one cache line, and a lock that parks threads can be faster.

## The ABA problem

Thread 1 reads head = A and A.next = B. Before it swaps, others pop A, pop B and push A back. Thread 1's compare succeeds, since head is A, and installs B, which is no longer in the stack. Garbage-collected languages avoid the worst form, because a node cannot be recycled while someone references it, but reusing node objects in a pool brings it back. The cures are tagging the pointer with a counter, hazard pointers or epoch-based reclamation.

## Concurrent collections

| Need | Java | Go | Python |
|---|---|---|---|
| Shared map | `ConcurrentHashMap` | map + mutex, or `sync.Map` for mostly-read keys | dict + lock |
| Hand-off queue | `ArrayBlockingQueue` | channel | `queue.Queue` |
| Hot counter | `LongAdder` | `atomic.Int64` | lock |
| Read-mostly list | `CopyOnWriteArrayList` | atomic pointer to a slice | tuple swap |

Note what "thread safe" covers: each operation, not a sequence of them. Use `compute`, `merge` or `LoadOrStore` for compound updates. Iterators over concurrent maps are weakly consistent, which means they may or may not show concurrent changes.

## False sharing

Two counters on the same cache line are updated by different cores, and the line bounces between them although the code shares nothing. Padding or per-core cells (what `LongAdder` does) fixes it. It is a good thing to mention when asked why adding threads made a counter slower.

## In an interview

Reach for the library first. If asked to implement a lock-free stack or counter, write the retry loop, then volunteer the ABA problem, the memory reclamation question and the case where a mutex would be the better choice.
