## Two separate ideas

**CQRS** (Command Query Responsibility Segregation) separates the model that **changes** data from the models that **read** it. **Event sourcing** stores the **history of changes** as the source of truth instead of the current state. They're often used together, but each stands alone, and each carries real complexity.

## CQRS

In a typical CRUD design, one schema serves both writes and every kind of read. As the product grows, reads diverge: the order page needs a denormalised view joining five tables, search needs full text, analytics needs aggregates, and the mobile feed needs per-user precomputed lists. Bending one schema to all of them makes both writes and reads worse.

CQRS splits the system in two:

- The **command side** validates commands (`PlaceOrder`, `CancelOrder`), enforces invariants, and writes to a model optimised for consistency (normalised tables, or an event store).
- The **query side** maintains one or more **read models** (projections), each shaped for a particular query: a denormalised document per order, a search index, a per-customer summary table. They're updated from the change stream (events or change data capture).

What you get: each read model is fast and simple, and read and write sides scale independently. What you pay: **eventual consistency**. A user who just placed an order may not see it in the list for a few hundred milliseconds. Handle that by reading your own writes from the command side, or by returning the new state in the command response. You also run more infrastructure.

## Event sourcing

Instead of storing an account's current balance, store every event: `AccountOpened`, `Deposited(100)`, `Withdrew(30)`, `Deposited(50)`. The current state is a **fold** over the events: 0 + 100 − 30 + 50 = 120. The event store is an append-only log per entity (an **aggregate**), with optimistic concurrency on the version number so two commands can't append conflicting events.

Benefits:

- **Complete audit history**, by construction. Valuable in finance, healthcare, logistics and compliance.
- **Time travel**: rebuild the state as of any past moment, which helps debugging and answering "what did we know when?".
- **New projections from old history**: build a new read model months later by replaying all events.
- Natural fit with event-driven integration: the events are already there to publish.

Traps:

- **Event schema evolution**: events are immutable and live forever. You need versioning and **upcasters** that translate old event shapes into new ones.
- **Replay cost**: an aggregate with 100,000 events is slow to load. Take periodic **snapshots** (state at version N) and replay only from there.
- **Correcting mistakes** means appending compensating events, not editing history. Deleting personal data (GDPR) needs crypto-shredding or separate PII storage.
- **Querying** the event store directly is awkward, so you almost always need CQRS read models too.
- It's a steep learning curve for teams and easy to overuse: most CRUD entities don't need it.

## Worked example: a wallet service

- Commands: `TopUp`, `Spend`, `Refund`. The command handler loads the wallet (snapshot + recent events), checks invariants (balance ≥ amount), and appends events with `expected_version = 412`. A concurrent append fails and is retried.
- Volume: 5M wallets, ~40 events per wallet per month, so 200M events/month. Snapshots every 100 events keep loads under ~100 events.
- Projections: `wallet_balance` (key-value, for the app), `transactions_by_user` (paginated history), `daily_ledger` (warehouse, for finance), and a fraud stream. Each is rebuilt by replaying events if its logic changes.
- Audit: finance asks why a balance was $12 on 3 March. Replay to that timestamp and show every event.

## When to use what

- **Plain CRUD**: most services. Use it until you hit real read/write tension.
- **CQRS without event sourcing**: read models fed by change data capture from a normal database. That's common and moderate in complexity.
- **Event sourcing + CQRS**: the domain is naturally a ledger or workflow, audit and history are core requirements, and the team can operate it.

## What interviewers probe

- **Mid level:** explain read models and why they lag behind writes.
- **Senior:** design projections, handle read-your-writes, optimistic concurrency on aggregates, snapshots and event versioning.
- **Staff:** judge when the complexity pays off, data retention and privacy in immutable logs, rebuild and migration strategies at scale, and team skill and ownership implications.
