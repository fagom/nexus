## The problem: no transaction spans services

Placing an order touches several services: **orders** creates the order, **payments** charges the card, **inventory** reserves stock, **shipping** books a courier. In a monolith with one database, a single transaction makes it all-or-nothing. Across services, each with its own database, there's no shared transaction. Two-phase commit (2PC) exists, but it locks resources across services, stalls when the coordinator fails, and most modern datastores and brokers don't support it. So we need consistency **without** distributed transactions.

## Sagas

A **saga** is a sequence of local transactions, one per service. Each step commits on its own and triggers the next. If a step fails, the saga runs **compensating transactions** to undo the earlier steps' business effects:

| Step | Action | Compensation |
|---|---|---|
| 1 | orders: create order (PENDING) | mark order CANCELLED |
| 2 | payments: authorise $80 | void the authorisation |
| 3 | inventory: reserve 2 items | release the reservation |
| 4 | shipping: book courier | cancel the booking |
| 5 | orders: mark CONFIRMED | (none, it's the last step) |

If inventory fails at step 3, the saga voids the payment, then cancels the order. Compensations are **semantic** undos, not rollbacks. A sent email can't be unsent; you send a correction. Some effects need careful ordering: put irreversible steps (like actually capturing payment) as late as possible, after the steps that are likely to fail.

During the saga, other readers can see intermediate states (an order that's PENDING). That's the price of giving up isolation, and you design for it with explicit states and with **semantic locks** (e.g. a reservation that blocks double-selling).

## Orchestration vs choreography

**Orchestration**: a central saga orchestrator (a workflow engine such as Temporal, AWS Step Functions or Camunda, or your own state machine) tells each service what to do and handles failures. The flow is explicit in one place, easy to monitor and change, and timeouts and retries are centralised. The risk is that the orchestrator becomes a place where too much business logic accumulates.

**Choreography**: no central coordinator; each service reacts to events (`OrderCreated` → payments charges → `PaymentAuthorised` → inventory reserves …). It's loosely coupled and simple for 2–3 steps, but the flow is implicit and spread across services, which makes longer sagas hard to understand, test and debug.

Rule of thumb: choreography for short, stable flows; orchestration once there are more than ~3 steps, branching, or human tasks.

## The dual-write problem and the transactional outbox

Every step needs to **update its database and publish an event**. Doing both naively is broken:

- Write to the DB, then publish. If the process crashes in between, the order exists but no event is ever sent, and the saga stalls forever.
- Publish, then write. If the write fails, you've announced something that didn't happen.

The **transactional outbox** fixes this. In the *same local transaction* as the business change, insert the event into an `outbox` table:

```sql
BEGIN;
  INSERT INTO orders (id, status, …) VALUES ('9f2', 'PENDING', …);
  INSERT INTO outbox (id, topic, payload) VALUES (gen_random_uuid(), 'orders', '{"type":"OrderCreated",…}');
COMMIT;
```

A separate **relay** reads the outbox and publishes to the broker, marking rows as sent. It can poll the table or use **change data capture** (e.g. Debezium reading the database log). Either both the order and the event exist, or neither does. The relay may publish an event twice (crash after publishing, before marking it sent), so consumers must be **idempotent**: they keep a table of processed event ids and update it in the same transaction as their own change. That table is sometimes called the *inbox*.

## Worked example: failure in the middle

1. orders commits `PENDING` + `OrderCreated` in the outbox. The relay publishes.
2. payments consumes it, authorises $80, and commits the authorisation + `PaymentAuthorised` in its own outbox.
3. inventory consumes it, finds only 1 of 2 items, and commits a `ReservationFailed` event.
4. The orchestrator, or payments under choreography, reacts: void the authorisation, commit `PaymentVoided`.
5. orders consumes it, marks the order `CANCELLED`, and notifies the customer.
6. A duplicate `PaymentAuthorised` delivery arrives an hour later. inventory sees the event id in its inbox and ignores it.

## What interviewers probe

- **Mid level:** why you can't use one DB transaction across services; what an event-driven flow looks like.
- **Senior:** design a saga with compensations, choose orchestration or choreography, and explain dual writes, the outbox and idempotent consumers.
- **Staff:** visible intermediate states and their business implications, workflow engines as platform, reconciliation jobs that catch what sagas miss, and observability for long-running business processes.
