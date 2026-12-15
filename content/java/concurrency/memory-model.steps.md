## 1
One thread sets `data = 42; ready = true;`. Another, without synchronisation, may see `ready` as true while `data` is still 0, or may never see the change at all. The JIT can read a flag once and loop forever on the cached value, a bug that often appears only after warm-up.

## 2
Declare `volatile boolean ready`. A thread that reads `true` is guaranteed to see `data = 42`, because the write to the volatile happens-before the read of it, and everything done earlier is carried along. Unlocking and then locking the same monitor, starting a thread and joining one give the same guarantee.

## 3
`volatile int count; count++` is read, add and write, so two threads can both read 5 and both write 6. Volatile makes each access visible but does not make the three atomic. Use `AtomicInteger.incrementAndGet`, or a lock when several fields must change together.
