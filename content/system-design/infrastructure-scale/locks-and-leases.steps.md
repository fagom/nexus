## 1
Two workers both picking up the same order could charge it twice. A lock is one way to ensure only one of them acts. If doing it twice would be harmless, you may need no lock at all.

## 2
The pause can be a long garbage collection or a stalled virtual machine. A lock with a timeout alone cannot prevent this.

## 3
The check happens in the storage itself: a write with token 33 is rejected once 34 has been seen. The lock service alone cannot enforce it.

## 4
A single lock server that fails over to a replica may forget a grant it had just made. Consensus avoids that. Writes then need a majority of five, so two failed nodes do not stop the service.

## 5
If heartbeats stop, the session expires and its locks are freed. Short timeouts recover quickly and risk false expiry. A client that loses contact should stop its work before the lease could have expired.

## 6
If a thousand clients watched the lock itself, each release would wake all of them to compete. This avoids a burst of requests each time the lock changes hands. The queue of waiters also gives fairness, since the lock passes in arrival order.

## 7
`UPDATE ... WHERE version = 7` detects the conflict without any lock service and cannot be held by a dead client. Reach for a distributed lock only when the protected resource cannot check a version itself.
