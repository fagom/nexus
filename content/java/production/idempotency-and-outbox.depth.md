## Going deeper

Handle the in-progress case: a second request arriving while the first is still running should get a conflict or wait, not start again. Scope keys by caller so one client cannot read another's result. Store enough of the response to replay it. For the outbox, order by a sequence per aggregate, and select rows with `FOR UPDATE SKIP LOCKED` so several relays can run without sending the same row together.

## Harder questions, answered

**Can you get exactly-once delivery?** Not over an unreliable network; you get at-least-once delivery with exactly-once effects through deduplication.

**Where does the consumer deduplicate?** In the same transaction as its change, with a unique constraint on the event id.

## A worked example

```sql
create table idempotency (
  key text primary key,
  request_hash text not null,
  status int,
  response text
);
```

```java
@Transactional
public Response pay(String key, Payment p) {
    if (!keys.tryInsert(key, hash(p))) return keys.storedResponse(key, hash(p));
    Charge c = charges.save(p);
    outbox.save(new Event("PaymentRecorded", c.id()));
    return keys.complete(key, Response.created(c.id()));
}
```

The key, the charge record and the event commit together or not at all. Reusing a key with a different body is a client bug and should be rejected, which is what the hash detects. A call to an outside payment provider cannot be part of this transaction: record the intent first, call the provider with the same key, then record the outcome.

## Common mistakes

- A new key on each retry, which defeats the purpose.
- Checking for the key and inserting it in two steps.
- Keys that expire before clients stop retrying.
- Publishing the event directly after commit and hoping.
- Consumers that are not safe to run twice.

## What interviewers probe

State plainly that exactly-once delivery across a network is not available, and that you get exactly-once effects from at-least-once delivery plus deduplication. Explain why the outbox solves the dual-write problem, and compare a polling relay with change data capture from the database log. Ordering is a follow-up: publish by aggregate ID so events for one order stay in sequence.

## Check yourself

**The relay crashes after publishing and before marking the row. What happens?** It publishes again on restart. The consumer records processed event IDs, or makes its change naturally repeatable, such as setting a status rather than adding to a total.

## Practice

Write the endpoint with its key table and send the same request twice, then twice at the same moment from two threads. Exactly one charge should exist each time. Kill the process between saving and publishing, first without an outbox and then with one, and see which loses the event.

Decide how long keys are kept, what happens to a key whose first attempt is still running and what a client should do on 409. Writing those three rules down turns an idea into a design. A sensible default is to keep keys for at least as long as clients retry, commonly a day, and to clean them up with a scheduled job.

## In one minute

Retries are unavoidable, so make repeats harmless with a client-chosen key stored under a unique constraint alongside the result. Write events to an outbox in the same transaction as the data and publish them afterwards. Delivery is at least once, so every consumer must tolerate duplicates. Together these give effects that happen exactly once.
