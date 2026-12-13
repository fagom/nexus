## What a transaction promises

A transaction groups several reads and writes into one unit. **ACID** names its guarantees:

- **Atomicity**: all of the writes happen, or none do. A crash halfway through leaves no partial transfer.
- **Consistency**: the application's invariants (balances never negative, foreign keys valid) hold before and after. This is mostly the application's job, helped by constraints.
- **Isolation**: concurrent transactions don't interfere in harmful ways. *How* isolated is configurable, and it's where the subtle bugs live.
- **Durability**: once committed, data survives crashes (write-ahead log flushed to disk, and usually replicated).

## Anomalies, from mild to severe

Under concurrency, these things can go wrong:

- **Dirty read**: you read another transaction's uncommitted write, which may then roll back.
- **Non-repeatable read**: you read a row twice in one transaction and get different values, because someone committed in between.
- **Phantom read**: you run the same query twice and new rows appear (`SELECT … WHERE room = 4 AND date = '2026-12-20'`).
- **Lost update**: two transactions read a counter (10), both add 1, both write 11. One increment vanishes.
- **Write skew**: two transactions each read overlapping data, make a decision, and write *different* rows. Each write is fine alone, but together they break an invariant. Classic example: "at least one doctor must be on call". Alice and Bob both check that 2 are on call, and both go off call at the same time. Now zero are on call.

## Isolation levels

| Level | Prevents | Still allows |
|---|---|---|
| Read uncommitted | (almost nothing) | dirty reads and all the rest |
| **Read committed** (Postgres and Oracle default) | dirty reads | non-repeatable reads, lost updates, write skew |
| **Repeatable read / snapshot isolation** (MySQL InnoDB default; Postgres RR) | the above, plus non-repeatable reads, mostly phantoms | **write skew** |
| **Serializable** | everything: the result equals *some* serial order | nothing, at a cost |

**How databases implement them:**

- **MVCC** (multi-version concurrency control): writers create new row versions; readers see a consistent **snapshot** as of their start time, so readers never block writers. That's the basis of read committed and snapshot isolation in Postgres, MySQL and Oracle.
- **Two-phase locking (2PL)**: transactions take shared and exclusive locks and hold them until commit. It's serializable but blocks heavily and deadlocks.
- **Serializable Snapshot Isolation (SSI)**, in Postgres `SERIALIZABLE`: snapshot isolation plus tracking of read/write dependencies. It aborts a transaction that would create a non-serializable pattern, so applications must **retry** on serialization failures.

## Practical tools at weaker levels

Most applications run at read committed and protect specific invariants explicitly:

- **Atomic updates**: `UPDATE accounts SET balance = balance - 80 WHERE id = 7 AND balance >= 80` avoids read-modify-write races entirely. Check the affected row count.
- **Row locks**: `SELECT … FOR UPDATE` locks the rows you're about to change.
- **Optimistic concurrency**: store a `version` column, and `UPDATE … SET …, version = version + 1 WHERE id = 7 AND version = 12`. Zero rows updated means someone else got there first; re-read and retry.
- **Constraints**: unique indexes and check constraints are enforced by the database regardless of isolation level. A unique index on `(room, date)` prevents double booking far more robustly than application checks. Exclusion constraints handle overlapping time ranges.
- **Materialise the conflict** for write skew: create a row to lock (e.g. one row per on-call shift) so concurrent transactions collide on it.

## Across services

A transaction can't span two services' databases (see the sagas lesson). Distributed SQL databases (Spanner, CockroachDB) provide serializable transactions across shards using consensus and careful timestamping, at higher latency. Between independent services, use sagas, the outbox pattern and idempotency instead.

## Worked example: booking seats

A concert has 500 seats; 20,000 people try to buy in the first minute.

- **Naive**: `SELECT count(*) FROM tickets` → if under 500, `INSERT`. Under read committed, hundreds of concurrent transactions see 499 and all insert: oversold.
- **Better**: a seat inventory row per seat with `status`, and `UPDATE seats SET status='held', holder=$u, held_until=now()+'10 min' WHERE seat_id=$s AND status='free'`. Exactly one transaction succeeds per seat; the others see 0 rows updated and are offered another seat.
- **Contention**: a single hot "seats remaining" counter row would serialise everyone. Per-seat rows spread the locks.
- Expired holds are released by a background job; payment confirmation converts `held` to `sold`, idempotently.

## What interviewers probe

- **Mid level:** what ACID means, and how to avoid a lost update.
- **Senior:** anomalies per isolation level, MVCC, write skew with an example, and choosing atomic updates, locks, optimistic concurrency or constraints.
- **Staff:** serializability costs and retry behaviour at scale, contention hot spots, transactions in distributed SQL vs sagas across services, and correctness guarantees in money-moving systems.
