## Decisions and trade-offs

- **Exact rank for the top, approximate elsewhere:** a percentile is enough for player two million.
- **Shard by score range or by user,** trading easy ranking against even load.
- **Ties:** define an order, such as who reached the score first.

## How it fails

The in-memory set is lost and must be rebuilt from the database. Cheaters submit impossible scores. Season rollover deletes or resets while writes continue.

## In production

Accept scores only from a trusted server with validation, keep the durable record elsewhere, and be able to remove a player and recompute. Watch write rate and memory, and snapshot each season before resetting.
