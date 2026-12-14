## Decisions and trade-offs

- **Isolation level:** stronger levels prevent more anomalies and cause more waiting or retries. Know your database's default rather than assuming.
- **Pessimistic or optimistic:** lock the row when conflicts are common; check a version when rare.
- **Scope:** keep transactions short and free of remote calls.

## How it fails

Two requests read the same value, both pass a check and both write: the classic lost update, or its cousin write skew, where the rows differ and no single row conflicts. Deadlocks appear when transactions lock in different orders. A forgotten open transaction holds locks and stops cleanup of old row versions, slowly degrading the database.

## In production

Put invariants where the database can enforce them: unique and check constraints, conditional updates. Retry the whole transaction on serialisation failures and deadlocks, which requires it to be safe to repeat. Set statement and idle-transaction timeouts. Monitor lock waits and long-running transactions, and test concurrency with many parallel clients, since single-user tests never find these.
