## Decisions and trade-offs

- **CQRS without event sourcing** is common and much simpler: separate read models fed by changes.
- **Event sourcing** gives history and rebuilds, and makes every past event format something you support for ever.
- **Use it for** domains where the history is the point, such as ledgers, not for ordinary records.

## How it fails

A user saves and the screen still shows the old value because the read model lags. Replaying events re-sends e-mails. Rebuilding takes days. Personal data written into an immutable log cannot easily be deleted. Events that describe database changes rather than business facts lock the design to its first schema.

## In production

Version event schemas and keep upcasters tested. Snapshot long streams. Separate side effects from state rebuilding. Monitor projection lag and show users their own write immediately. Plan erasure from the start, for instance by encrypting personal fields with per-person keys that can be destroyed.
