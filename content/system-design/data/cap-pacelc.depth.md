## Decisions and trade-offs

- **During a partition** choose per operation: refuse (stay consistent) or accept (stay available and reconcile).
- **The rest of the time** the trade is latency against consistency, which affects every request.
- **Quorums:** more replicas consulted gives fresher reads and slower, less available ones.

## How it fails

"Eventually consistent" is assumed to mean soon, and a lagging replica serves hours-old data. Conflict resolution by latest timestamp silently drops a concurrent write when clocks differ. A system chosen for availability ends up unavailable anyway because a dependency requires a majority.

## In production

Write down, per feature, what a stale or lost write would cost: a like count and an account balance deserve different answers. Test partitions deliberately rather than trusting the label on the database. Monitor replica divergence and repair it. Offer users consistency where they notice, such as reading their own writes.
