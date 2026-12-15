## 1
Transferring from account 1 to 2 locks 1 then 2. A simultaneous transfer from 2 to 1 locks 2 then 1. Each gets its first lock and reaches for the second. It only happens with unlucky timing, so tests often pass.

## 2
Neither releases what it holds, so neither can continue. Other requests needing those accounts queue behind them, and the service slowly fills with waiting threads. A thread dump shows the cycle.

## 3
Mutual exclusion, hold and wait, no preemption and circular wait must all be present. Every prevention technique removes one: lock all at once, allow a timeout, or order the acquisition.

## 4
`first, second = sorted([a, b], key=lambda x: x.id)` then lock in that order, whichever way the money flows. Both threads now compete for the same first lock, and the loser waits without holding anything.

## 5
`if not b.lock.acquire(timeout=0.1): a.lock.release()` and try again after a random pause. Without the randomness both can retry in step for ever, which is livelock: everyone busy and no progress.

## 6
A writer waiting behind a continuous stream of readers may never get in. A fair lock serves in arrival order, at the price of more context switches. The symptom is a few requests with enormous latency.

## 7
Postgres detects a cycle between two transactions updating rows in opposite order and aborts one with an error. Retry the whole transaction. Between services, A calling B while B calls A can exhaust both thread pools.
