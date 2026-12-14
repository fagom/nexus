## Going deeper

`ReentrantLock.tryLock` with a timeout turns a potential deadlock into a handled failure. A `ReadWriteLock` costs more per operation and only pays when reads are long and frequent; `StampedLock` offers optimistic reads and is not reentrant. Compare-and-set loops are efficient under low contention and spin under high contention, where `LongAdder` or partitioning helps. The function passed to `updateAndGet` may run several times, so it must have no side effects.

## Harder questions, answered

**How do you lock across several instances of a service?** A Java lock cannot. Use a database row lock or conditional update, or a distributed lock with a fencing token that the protected resource checks.

**What is the ABA problem?** A value changes and changes back, so compare-and-set succeeds although the world moved; a version stamp detects it.

## A worked example

```java
void transfer(Account a, Account b, long cents) {
    Account first  = a.id() < b.id() ? a : b;
    Account second = a.id() < b.id() ? b : a;
    synchronized (first) {
        synchronized (second) {
            a.debit(cents);
            b.credit(cents);
        }
    }
}
```

The order of locking depends on the IDs, not on the direction of the transfer, so two opposite transfers cannot deadlock. Both balances change while both locks are held, so no thread sees money missing. `debit` must still check for sufficient funds, inside the lock.

Across several servers these locks do nothing. There the same guarantee comes from a database transaction, locking rows in a fixed order.

## Common mistakes

- Locking on a `String` literal or boxed value that unrelated code may also lock.
- `ReentrantLock` without `unlock` in `finally`.
- Holding a lock during a network call, which queues every other thread behind that latency.
- Check-then-act on a concurrent map: use `computeIfAbsent` or `merge`.
- Two separate atomics that must agree. Each is safe alone; the pair is not.

## What interviewers probe

`synchronized` against `ReentrantLock`: the latter adds timeouts, interruptible waiting and fairness, at the cost of manual release. Know compare-and-set, which updates only if the value is unchanged and retries otherwise, and why `LongAdder` beats `AtomicLong` when many threads write. Name the four conditions for deadlock and which one your fix removes: fixed ordering removes circular wait.

## Check yourself

**When is a read lock worth it?** When reads greatly outnumber writes and each read takes long enough to outweigh the extra bookkeeping. For a single reference, publishing an immutable snapshot through a volatile field is often simpler and faster.

**How do you reduce contention?** Hold locks for less time, split one lock into several by key, or avoid sharing: give each thread its own data and combine at the end.

## Practice

Write a counter three ways: a plain field, `synchronized` and `AtomicInteger`. Increment each from eight threads a hundred thousand times and compare the totals. Then create a deadlock on purpose with two locks taken in opposite orders, take a thread dump and read it. Recognising that output once makes the real thing far quicker to diagnose.

Finally, implement a small bounded buffer with `wait` and `notifyAll`, checking the condition in a `while` loop, then replace it with `ArrayBlockingQueue` and compare the amount of code you have to trust.

## In one minute

Guard each rule with one lock covering every read and write it involves. Keep critical sections short and never do I/O inside them. Avoid deadlock by taking locks in a fixed order, and prefer atomics or concurrent collections when a single variable or map is all that is shared.

## One more question

**Is reading a shared `long` without a lock safe?** Not guaranteed. Make it volatile or use an atomic.
