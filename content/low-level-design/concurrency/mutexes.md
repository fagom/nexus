## What a lock promises

A mutex lets one holder into a critical section and, on release, publishes that holder's writes to the next. Both halves matter: exclusion and visibility.

## Writing it safely

Always pair acquire and release with a construct that runs on every exit path: `with lock:` in Python, `defer mu.Unlock()` in Go, `try/finally` in Java. Keep the guarded fields next to the lock and comment which lock guards what. Do not return a reference to guarded mutable state, or callers will use it without the lock; return a copy.

## Varieties

- **Plain mutex.** Taking it twice from the same thread deadlocks (Go, Python's `Lock`).
- **Reentrant mutex.** Keeps an owner and a count. Java's `synchronized` and `ReentrantLock`, Python's `RLock`.
- **Read–write lock.** Many readers or one writer. Watch for writer starvation, and note that you cannot upgrade a read lock to a write lock safely: two upgraders deadlock.
- **Spin lock.** Burns CPU while waiting. Right inside kernels and runtimes, rarely in application code.
- **Explicit lock objects** (Java `ReentrantLock`) add timed and interruptible acquisition, fairness and multiple conditions.

## Granularity

One big lock is easy to reason about and serialises everything. Many small locks allow progress in parallel and create ordering problems and broken invariants. Move in steps:

1. One lock, correct.
2. Measure. If threads queue on it, shorten the critical section: compute outside, assign inside.
3. Split independent state under separate locks.
4. Shard by key, so that unrelated keys take unrelated locks.

Sharding makes whole-structure operations such as size or iteration harder, since they must visit every shard and the result may be slightly inconsistent. Say that trade-off.

## Calling out while locked

Invoking a callback, listener or remote service while holding a lock is how deadlocks and stalls are born: the callee may take another lock, call back into you, or take seconds. Copy what you need, release, then call.

## Contention in practice

An uncontended lock is cheap. A contended one costs sleeping and waking threads, and can form a convoy where threads queue up behind one that was preempted while holding it. Symptoms are low CPU with poor throughput, and thread dumps full of waiters. Profilers for Go and Java can report time spent blocked on each lock; use them before rewriting anything.

## Alternatives

If the state is a single counter or flag, use an atomic. If it is read constantly and written rarely, publish immutable snapshots through an atomic reference. If one component owns the state and others request changes, a queue and a single worker removes the lock altogether.
