## Decisions and trade-offs

- **Prevent by ordering,** avoid by timeouts, or detect and abort.
- **One coarse lock** removes cycles and costs parallelism.

## How it fails

Two code paths take locks in opposite order, a task waits for another in the same full pool, a lock is held while calling out, and database transactions deadlock and are not retried.

## In production

Take thread dumps before restarting, alert on lack of progress, document lock order and retry aborted transactions.
