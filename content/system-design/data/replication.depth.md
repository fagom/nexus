## Decisions and trade-offs

- **Synchronous or asynchronous:** synchronous loses no acknowledged write and waits for the replica, stopping if it is gone; asynchronous is fast and can lose recent writes on failover.
- **Read from followers?** It scales reads and shows stale data, including a user's own change.
- **Automatic failover** recovers quickly and can act on a false alarm.

## How it fails

Replication lag grows during a bulk write and users see old data. A promoted follower lacks the last transactions. Two nodes both believe they are leader and accept writes that must later be reconciled by hand. A replica is mistaken for a backup, and a bad delete is faithfully copied to all of them.

## In production

Alert on lag in seconds. Route reads that must be current to the leader, or wait for the follower to reach the write's position. Use fencing so an old leader cannot write. Rehearse failover, including reconnecting clients. Keep separate point-in-time backups and test restoring them.
