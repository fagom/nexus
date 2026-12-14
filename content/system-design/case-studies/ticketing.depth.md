## Decisions and trade-offs

- **Hold length:** long holds are kind to buyers and keep seats from others.
- **Admission queue:** letting a bounded number in protects the database and must be visibly fair.
- **Consistency over availability** for the seat itself; browsing can be stale.

## In production

Enforce one sale per seat with a conditional update or unique constraint, not only an application check. Make expiry of holds reliable and payment idempotent, and decide what happens when payment succeeds after a hold expired. Bots are the adversary: rate-limit, require verified accounts and watch purchase patterns. Rehearse the on-sale at full load, since the whole traffic of the month arrives in a minute.
