## Requirements

"Design a distributed lock service." The strong answer starts by asking **what the lock protects**, because the answer changes the design.

- **Efficiency:** avoid doing the same work twice. An occasional double run is fine. A single cache node with an expiring key is enough.
- **Correctness:** two holders would corrupt data. You need consensus *and* the protected resource must take part.

**Functional:** acquire, release, renew, wait; leader election; small metadata storage; notification on change.

**Non-functional:** correct under crashes, pauses and partitions; highly available; low request rate compared with a database (coarse locks held for seconds to hours).

## Numbers

Thousands of clients hold locks and mostly renew them. 10,000 clients renewing every 10 seconds is 1,000 writes a second if each is a consensus write, which is why renewal is usually per **session** rather than per lock, and often does not need a log write.

## Why the simple version is wrong

```
SET lock owner NX PX 30000
```

1. Client A acquires.
2. A pauses for 40 seconds (garbage collection, swapping, VM migration).
3. The lock expires; B acquires and writes.
4. A wakes, still believes it holds the lock, and writes.

No timeout value fixes this. Also: a failover to a replica that had not received the key hands the lock to two clients.

## Deep dive 1: fencing tokens

The lock service returns a number that increases with every acquisition. The resource remembers the highest it has seen and **rejects anything lower**.

```
A gets token 33 … pauses
B gets token 34, writes with 34
A wakes, writes with 33 → rejected
```

Without the resource checking, a lock is advisory. In a database this is a conditional update on a version column. Chubby calls its version of this a *sequencer*; where a resource cannot check one, it delays re-granting an abandoned lock (lock-delay), which reduces but does not remove the risk.

## Deep dive 2: the service

Five replicas running consensus; one leader serves requests. Acquisitions are log entries, so they survive failover.

**Sessions:** a client keeps one session alive with periodic messages. Its locks and ephemeral entries vanish when the session ends.

**Master lease:** the leader holds a time-bounded promise that no other leader will be elected, letting it answer reads locally.

**Jeopardy and grace:** when a client cannot reach the leader, its library stops trusting its cache and waits through a grace period for a new leader, so a short election does not destroy sessions.

## Deep dive 3: watches and the herd

A thousand clients waiting for one lock must not all wake when it is released. Make each waiter watch only the one **ahead** of it (sequential ephemeral entries, as in ZooKeeper recipes).

For configuration and discovery uses, clients cache values and the service **invalidates** them before applying a change, so reads are free and never silently stale.

## Deep dive 4: leader election for your service

```
acquire(service/leader) → token
while holding: do work, attaching token to every write
on losing the session: stop immediately
```

The old leader may not know it has been replaced; only fencing makes this safe. Design work so that two brief leaders cause no harm where you can.

## When not to use a lock

- Idempotent writes make duplicates harmless.
- A compare-and-set on the record itself serialises without a separate service.
- A partitioned queue gives each key one consumer.

Offering these first is a strong signal.

## Failure modes

| Failure | Effect | Defence |
|---|---|---|
| Holder pauses | stale writer | fencing token |
| Holder dies | lock stuck until expiry | session timeout |
| Leader dies | pause during election | grace period, client retry |
| Partition | minority cannot grant | majority quorum |
| Lock service outage | dependants stall | cache last leader, degrade safely |
| Clock drift | lease believed valid too long | use monotonic clocks, keep margin |

## Rollout, operations and cost

Watch session expiries, elections, lock wait time and the number of watchers per node. A shared lock service is a critical dependency: give callers quotas, and resist teams using it as a database.

## In production

Google's *The Chubby lock service for loosely-coupled distributed systems* (OSDI 2006) covers coarse-grained locks, sessions and KeepAlives, grace periods, client caching with invalidation and sequencers. ZooKeeper and etcd offer the same building blocks.

## Debugging lock problems

Record for each lock its holder, acquisition time, lease expiry and fencing token, and expose them. A system stuck waiting usually has a holder that is alive but hung, so renewal continues while work does not; tie renewal to progress, not to a separate heartbeat thread. Unexplained double execution points at a pause longer than the lease, such as garbage collection or a stalled virtual machine. Measure pause times, size leases well above them, and verify the fencing token at the resource, which is the only protection that does not depend on timing.

## Avoiding the lock

Often the better design needs none: a conditional write, a unique constraint, partitioning work so each item has one owner, or idempotent processing that makes duplication harmless. Offer these first. A distributed lock is justified when an external action must not happen concurrently and cannot be made idempotent, and even then it should be coarse, rare and held briefly.

## Harder follow-ups, answered

**The lock service loses quorum.** No new leases are granted; holders keep working only until expiry and must then stop.

## The two-minute answer

"A consensus-backed service grants leases with fencing tokens; resources reject stale tokens, holders renew with progress, and I avoid locks where a conditional write will do."

## Follow-up questions

**Is a majority of independent cache nodes enough?** Without fencing it still depends on timing assumptions that pauses violate.

**Can you make a lock fair?** Queue waiters in order; fairness costs throughput.

**How long should the lease be?** Long enough to ride out normal pauses and elections, short enough for acceptable recovery; 10–15 seconds is a common starting point, justified by measuring.

**What if the protected resource is a third-party API?** It cannot check tokens. Use idempotency keys and accept that the lock only reduces duplicates.


## Implementing fencing in the resource

In a database:

```
UPDATE account
   SET balance = :new, fence = :token
 WHERE id = :id AND fence < :token
```

Zero rows updated means a newer holder has been there; abort. If one holder writes several times with the same token, use `fence <= :token`. In an object store use conditional writes on a version or ETag. In your own service, keep the highest token per key and persist it, or a restart forgets it.

## Leases and clocks

A lease is a promise measured in time, and both sides must measure it safely. The holder should time from **when it sent** the request, not when the reply arrived, and use a monotonic clock that does not jump with NTP corrections. The service waits slightly longer than the holder assumes. That margin covers drift in clock *rate*; it cannot cover a pause between checking the lease and writing, which is why fencing remains necessary.

## Where consensus fits

Five replicas tolerate two failures. Writes need three acknowledgements, so place replicas in three or more failure domains. The leader serves reads under its own lease to avoid a round trip per read. Membership changes are done one node at a time so two majorities never exist.

Reads from a follower can be stale: acceptable for discovery hints, never for "do I hold the lock?".

## Common building blocks

| Need | Construction |
|---|---|
| Leader election | one lock plus a fencing token |
| Service discovery | ephemeral entries plus watches |
| Barrier | count children, watch the last one |
| Configuration | versioned node plus watch |
| Work assignment | leader writes a map that workers watch |

## A design exercise interviewers like

"Only one instance should send the daily report." A lock works, but if the holder dies after sending and before recording it, the report is sent again. Better: a unique row `(report, date)` claimed before sending, with the send call carrying that key. The lock service is then unnecessary, which is often the best answer.


## Numbers to have ready

A consensus write inside a region costs a few milliseconds; across regions, tens to hundreds. A five-node group handles thousands to tens of thousands of small writes a second, which is plenty for coarse locks and far too little for a lock per database row. An election after leader failure takes seconds. If your design needs a lock on every request, the design is wrong: partition ownership instead, so one worker holds a lease on a whole shard for minutes and handles its requests without asking anyone.

## Shard ownership pattern

Divide keys into a few thousand shards. A coordinator assigns each shard to a worker with a lease and an epoch. Workers serve their shards, stamping the epoch on writes. When a worker fails, its shards move and the epoch rises, so late writes are rejected. Draining before a deploy hands shards over deliberately, avoiding the lease-expiry pause. This is how one lock service coordinates a very large data plane without being on its request path.
