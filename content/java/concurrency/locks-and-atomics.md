## Mutual exclusion

`synchronized (monitor)` or `lock.lock(); try { ... } finally { lock.unlock(); }`. `ReadWriteLock` lets readers share. Atomics (`AtomicInteger`, `AtomicReference`) use compare-and-set: read, compute, swap only if unchanged, else retry.

## Contention

A lock that many threads want turns parallel work into a queue. Reduce the time held, split the data into independent parts, or avoid sharing.

## Decisions and trade-offs

- **Coarse or fine locks?** Coarse is correct and may be slow; fine-grained is faster and riskier. Start coarse, measure.
- **Optimistic (CAS, version columns) or pessimistic?** Optimistic wins when conflicts are rare, and wastes work when they are common.

## How it fails

- Deadlock: threads wait forever and the pool drains.
- Calling unknown code (a listener) while holding a lock can re-enter or deadlock.
- A remote call under a lock turns a slow dependency into a stopped service.
- Locks in one process do nothing across several instances. That needs the database or a distributed lock with fencing.

## In production

A thread dump (`jcmd <pid> Thread.print`) shows who holds what; the JVM reports monitor deadlocks. Alert on stalled progress, not only on errors, since a deadlocked service returns nothing at all.
