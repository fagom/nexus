## Three separate problems

- **Visibility:** a thread may keep using a stale value, such as a stop flag it never re-reads.
- **Ordering:** writes may appear in a different order to other threads.
- **Atomicity:** a compound operation can be interrupted.

## The tools

`volatile` solves the first two for one variable. `synchronized` and `Lock` solve all three for the region they guard. `final` fields set in a constructor are visible once the object is published. Atomics make single-variable updates indivisible.

## Decisions and trade-offs

- The easiest safe design is not to share mutable state: immutable objects, confinement to one thread, or passing messages through a queue.
- A lock is simple to reason about; lock-free code is fast and hard to get right. Use the JDK's concurrent classes rather than writing your own.

## How it fails

These bugs pass tests. They depend on the JIT's optimisations, CPU architecture and load, so they appear on ARM servers or after warm-up: a loop that never sees `running = false`, or a half-initialised object read through a racy field.

Double-checked locking without `volatile` is the classic example.

## In production

Document which lock guards which field. In code review, ask of every shared mutable field: who writes it, who reads it, and what creates the happens-before edge between them. If nobody can answer, it is a bug waiting for load.
