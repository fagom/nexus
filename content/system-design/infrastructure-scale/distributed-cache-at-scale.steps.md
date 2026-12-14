## 1
So a drop from 99% to 98%, perhaps from a deploy that changes key names, doubles database traffic within seconds.

## 2
Deleting rather than updating is idempotent and avoids two writers leaving the older value. The next read refills.

## 3
Without protection the stale value can stay until it expires, which might be hours, and nothing reports an error.

## 4
Others wait a few milliseconds and retry, usually finding the value. A popular key then costs one database query.

## 5
The delete is derived from what was committed, so it cannot be forgotten by a code path or lost with a process.

## 6
Entries there are short lived, trading a little staleness for not overloading the rest of the pool during a failure.

## 7
The stale value is then cached until the next write, although the invalidation arrived correctly. Delete a second time after the replication delay, or refill recently written keys from the primary.

## 8
Reads elsewhere keep using the nearby replica, so the cost falls only on the few keys just changed.

## 9
This is why losing a cache tier is treated as seriously as losing the database.
