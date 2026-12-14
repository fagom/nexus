## 1
A consumer that checks in a tight loop uses a full core to do nothing. Sleeping 100 ms between checks adds up to 100 ms of delay. A condition variable lets it sleep and be woken exactly when something changes.

## 2
If unlocking and sleeping were separate, a producer could add an item and notify in between. Nobody is waiting yet, so the signal is lost and the consumer sleeps for ever. `wait()` closes that gap.

## 3
The producer holds the same lock while appending and calling `notify()`. That keeps the change and the announcement consistent with the consumer's check. A notification is only a hint that the state may have changed.

## 4
Being woken does not give the thread the lock. It queues for it, and returns from `wait` only once it holds it. Another thread may run first and change the state again.

## 5
So write `while not queue: cond.wait()`, never `if`. The loop rechecks the real condition after every wake-up, which handles stolen items, spurious wake-ups and a `notify_all` that was meant for someone else.

## 6
`notify_all` with a hundred waiters wakes them all to fight for one item. `notify` wakes one, but if producers and consumers share a condition it may wake the wrong side. Two separate conditions, `not_empty` and `not_full`, solve this.

## 7
`queue.Queue(maxsize=100)` already blocks producers when full and consumers when empty, with the loops and signalling written correctly. Show the hand-built version to explain it, and say you would use the library in production.
