## Decisions and trade-offs

- **Exactness:** a like count can lag and be approximate; a stock level cannot.
- **Shard the counter** to spread writes and pay on read, or aggregate a log and accept delay.
- **Idempotent increments** need remembering who was counted.

## How it fails

A single row becomes the hottest thing in the database. Retries count twice. A shard is lost and the total goes backwards, which users notice. Reading hundreds of shards per view makes reads the new problem.

## In production

Cache totals and recompute periodically from the source events so drift is corrected. Watch hot keys and write latency. Decide whether counts may ever decrease visibly, and filter automated traffic where money depends on the number.
