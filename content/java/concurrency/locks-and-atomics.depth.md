## Going deeper

`ReentrantLock.tryLock` with a timeout turns a potential deadlock into a handled failure. A `ReadWriteLock` costs more per operation and only pays when reads are long and frequent; `StampedLock` offers optimistic reads and is not reentrant. Compare-and-set loops are efficient under low contention and spin under high contention, where `LongAdder` or partitioning helps. The function passed to `updateAndGet` may run several times, so it must have no side effects.

## Harder questions, answered

**How do you lock across several instances of a service?** A Java lock cannot. Use a database row lock or conditional update, or a distributed lock with a fencing token that the protected resource checks.

**What is the ABA problem?** A value changes and changes back, so compare-and-set succeeds although the world moved; a version stamp detects it.
