## 1
### Repeat: retries will happen

Imagine you pay for a train ticket on your phone. The app shows a spinner for twenty seconds, then "Something went wrong." Did the ₹1,850 leave your account? Did a ticket get booked? You don't know, and neither does the app. Most people tap "Pay" again. If the system isn't designed for this moment, they've just bought two tickets.

The caption: *"The client cannot know whether the first attempt worked."* The picture shows one box: `request (key abc)`.

### Why duplicates are guaranteed

Networks and processes fail between *doing* and *telling*:

```
client ──request──▶ server ── charge card ✓ ── write order ✓ ── response ──✗ (lost / timed out)
client: "no answer… I'll retry"  ──request──▶ server: charges AGAIN
```

Three independent sources of repetition:

1. **The client retries** after a timeout, a dropped connection, a 502 from the gateway, or an impatient user double-clicking
2. **Infrastructure retries**: load balancers, service meshes, HTTP clients, SDKs retry automatically (the previous lesson)
3. **Messaging delivers at least once:** brokers redeliver a message if the consumer crashed before acknowledging, or a rebalance happened mid-processing (the messaging lesson)

You cannot build a network where each message is delivered *exactly once* (the Two Generals problem). What you can do is **make repeating harmless**, so "at-least-once delivery + idempotent processing" *behaves* like exactly-once.

### Idempotent: same effect once or ten times

An operation is **idempotent** if performing it multiple times has the same effect as once. Think of a lift button: pressing "5" ten times still takes you to floor 5. Compare a toggle: pressing the light switch ten times leaves it off.

| Idempotent by nature | Not idempotent |
|---|---|
| `PUT /users/55/email` with a value | `POST /orders` (creates a new one each time) |
| `DELETE /orders/812` (gone is gone; second call: 404 or 204) | `balance = balance + 500` |
| `SET status = 'PAID' WHERE id = 812` | `INSERT` without a unique key |
| An upsert keyed by a natural id | Sending an email or SMS |
| `GET` | Charging a card, `counter++` |

Two approaches to the non-idempotent ones: **redesign the operation** (replace "add 500" with "set the ledger entry `txn-9f2` to +500", which can be applied twice safely because the entry id makes the second a no-op), or **wrap it with an idempotency key**.

### Idempotency keys

The client generates a unique key **once per logical operation** (a UUID created when the user opens the payment screen, *not* regenerated on retry) and sends it with every attempt:

```
POST /payments
Idempotency-Key: 7c9e6679-7425-40de-944b-e07fc1f90ae7
{ "orderId": 812, "amountPaise": 185000 }
```

The server's promise: *the same key, with the same request, produces the same result, and the work is done at most once.* Stripe, Razorpay, PayPal, AWS and most payment APIs work this way.

### Which operations need it

Anything with side effects that must not repeat: create order, charge or refund, transfer money, send a notification, book a seat, issue a coupon, start a long job, call an external API that isn't idempotent. For the client, the rule is simple: **if you might retry it, give it a key.**

### Where keys come from

- **Client-generated UUID** per user action (stable across retries of that action)
- A **natural key** that identifies the intent: `(customerId, cartId, cartVersion)`, a booking reference, an upstream event id
- For **message consumers**: the message's own unique id (event id, or topic-partition-offset)

Not suitable: a random value generated *per attempt* (defeats the purpose), a timestamp, or the request body hash alone when two identical purchases are legitimate (two cups of tea, same cart: the key should represent *the intent*, not the content).

### Reading the diagram

One box: `request (key abc)`. **The key rides along with the request and stays the same on every retry; it is the server's only way to recognise "this is the same attempt again" rather than a new purchase.** Say what goes wrong if the client generates a fresh key for each retry.

### What an interviewer will push on

*"Why do duplicates happen, and why can't we just prevent them?"* "A client can't tell whether a timed-out request succeeded, infrastructure retries silently, and brokers deliver at least once; exactly-once delivery isn't achievable over an unreliable network. So I make processing idempotent, using idempotency keys or naturally idempotent operations."

*"What's an idempotency key?"* "A unique token generated once per logical operation and sent on every attempt, so the server can detect repeats and return the original result without redoing the work."

> **New words**
> - **Idempotent:** repeating has the same effect as doing it once.
> - **Idempotency key:** a client-supplied token identifying one logical operation.
> - **At-least-once delivery:** messages may repeat but are never lost.
> - **Exactly-once (effect):** at-least-once delivery plus idempotent handling.
> - **Intent:** the user's single action, regardless of retries.
> - **Upsert:** insert-or-update by key.
> - **Two Generals problem:** the impossibility of certainty over an unreliable link.
> - **Side effect:** a change outside the function's return value.

### Check yourself

**1. Is `DELETE /orders/812` idempotent?**
Yes: after the first call the order is gone, and repeats leave the same end state.

**2. Why must the client reuse the same key when retrying?**
The key is how the server recognises a repeat; a new key would look like a new operation.

## 2
### Remember: key to result

The caption: *"The same key returns the same answer without doing the work again."* The picture adds `one transaction (order and event)` and `relay (reads outbox)`: `request → one transaction → relay`.

### The server side: store the key with the result

```sql
CREATE TABLE idempotency_keys (
    key            text PRIMARY KEY,                -- the uniqueness constraint IS the lock
    request_hash   text        NOT NULL,            -- detect the same key used with a different body
    status         text        NOT NULL,            -- IN_PROGRESS | COMPLETED
    response_code  int,
    response_body  jsonb,
    created_at     timestamptz NOT NULL DEFAULT now()
);
```

Algorithm:

```
1. Begin a transaction.
2. INSERT INTO idempotency_keys(key, request_hash, status) VALUES (?, ?, 'IN_PROGRESS')
      ON CONFLICT (key) DO NOTHING.
3. If the insert took effect (we are the first):
      do the business work (create the order, charge...), 
      store the response, set status = COMPLETED, COMMIT, return the response.
4. If the key already existed:
      - request_hash differs        → 422 "key reused with a different request"
      - status = COMPLETED          → return the STORED response (same code and body), do not redo anything
      - status = IN_PROGRESS        → another attempt is running: 409 Conflict (client retries shortly), or wait briefly
```

```java
@Transactional
public PaymentResponse pay(String key, PaymentRequest req) {
    String hash = sha256(canonicalJson(req));
    int inserted = jdbc.sql("INSERT INTO idempotency_keys(key, request_hash, status) VALUES (:k, :h, 'IN_PROGRESS') ON CONFLICT (key) DO NOTHING")
                       .param("k", key).param("h", hash).update();
    if (inserted == 0) {                                                       // seen before
        var row = jdbc.sql("SELECT request_hash, status, response_body FROM idempotency_keys WHERE key = :k").param("k", key).query(IdemRow.class).single();
        if (!row.requestHash().equals(hash)) throw new KeyReuseException(key);               // → 422
        if (row.completed()) return row.responseAs(PaymentResponse.class);                    // replay the stored answer
        throw new RequestInProgressException(key);                                            // → 409
    }
    PaymentResponse result = processPayment(req);                               // the one-time work
    jdbc.sql("UPDATE idempotency_keys SET status = 'COMPLETED', response_code = 201, response_body = :b::jsonb WHERE key = :k")
        .param("b", toJson(result)).param("k", key).update();
    return result;
}
```

The **primary key constraint** is what makes this safe under concurrency: if two retries arrive simultaneously, the database lets exactly one insert succeed; the other sees the conflict. (A check-then-insert in application code would race, the lost-update lesson again.)

Design details that matter:

| Question | Answer |
|---|---|
| **Scope of the key** | Per user/account (`(user_id, key)`), so one customer can't collide with, or probe, another's keys |
| **Store inside the same transaction as the work** | If the work rolls back, the key rolls back too, so the retry can try again |
| **What if the work calls an external API?** | The external charge isn't covered by your transaction. Pass **the same key downstream** to the provider (most accept one), record an `IN_PROGRESS` marker *before* calling and reconcile after a crash by querying the provider |
| **Expiry** | Keep keys 24 hours – 7 days (Stripe: 24 h); purge old rows |
| **Cache vs database** | Redis `SET key value NX EX` is fast but can lose data on failover; for money use the durable database |
| **Which responses to store** | Success and deterministic client errors; typically *not* 5xx (let a retry run again) |
| **Same key, different body** | Reject (422): it signals a client bug |

### Consumers: de-duplicate by message id

The same idea protects message handlers (the next lessons):

```java
@Transactional
void handle(OrderPlaced event) {
    int fresh = jdbc.sql("INSERT INTO processed_events(event_id) VALUES (:id) ON CONFLICT DO NOTHING").param("id", event.id()).update();
    if (fresh == 0) return;                          // already handled: do nothing, acknowledge
    inventory.reserve(event.items());                // runs at most once per event id, atomically with the marker
}
```

The marker and the business change commit **together**, so a crash anywhere leaves a consistent state: either both happened (a redelivery is skipped) or neither (a redelivery does the work).

### Naturally idempotent designs (prefer when possible)

| Instead of | Do |
|---|---|
| `UPDATE account SET balance = balance + 500` | Insert a **ledger entry** with a unique `txn_id`; balance is the sum |
| `INSERT` an order | `INSERT ... ON CONFLICT (order_ref) DO NOTHING` with a client-supplied reference |
| "Increment likes" | Insert `(user_id, post_id)` into a likes table with a unique constraint |
| "Send welcome email" | Record `welcome_sent_at` and send only if null, atomically (`UPDATE ... WHERE welcome_sent_at IS NULL`) |
| State changes | `UPDATE ... SET status = 'SHIPPED' WHERE id = ? AND status = 'PAID'` (a repeat updates 0 rows) |

### HTTP semantics

- Return the **same status and body** for a replayed key (maybe add a header `Idempotent-Replayed: true`)
- `POST` is not idempotent by definition; the key is *your* mechanism. An IETF draft standardises the `Idempotency-Key` header
- `PUT /orders/{client-generated-id}` is an alternative that makes creation idempotent through the URL

### Reading the diagram

Three boxes: `request (key abc)`, `one transaction (order and event)` and `relay (reads outbox)`. **The key is checked inside the transaction in the middle box, so the order, the stored result and the event are all committed together or not at all; the relay only starts after that commit.** Say what a second request with key `abc` receives once the first has completed.

### What an interviewer will push on

*"How would you implement idempotency for a payment API?"* "Require an `Idempotency-Key`, scoped per customer. In a transaction, insert the key with a request hash into a table with a unique constraint; if it already exists, return the stored response (or 409 while the first is running, 422 if the body differs). Do the work and store the response in the same transaction, pass the key to the card provider too, and expire keys after a day or more."

*"How do you make a message consumer safe against redelivery?"* "Record the message id in a processed-events table with a unique constraint in the same transaction as the business change, so a redelivery is detected and skipped."

> **New words**
> - **Unique constraint:** a database rule allowing a value only once.
> - **Request hash:** a fingerprint of the request body.
> - **`ON CONFLICT DO NOTHING`:** skip an insert that violates uniqueness.
> - **Replay:** returning the stored result for a repeated key.
> - **Ledger entry:** an immutable record from which balances are derived.
> - **Processed-events table:** a record of handled message ids.
> - **Reconcile:** compare and correct state with an external system.
> - **TTL:** how long a key is kept.

### Check yourself

**1. What does the server return when a key is reused with a different request body?**
An error (for example 422), because it signals a client bug rather than a retry.

**2. Why store the key in the same transaction as the business change?**
So both commit or roll back together, leaving no state where the work happened but the key is missing, or the reverse.

## 3
### Publish: write the event with the data

The caption: *"A relay sends it afterwards."* The picture's last box: `broker (at least once)`.

### The dual-write problem

After creating an order you also want to tell other services (inventory, email, analytics) by publishing an `OrderPlaced` event to a broker such as Kafka. The naive code:

```java
@Transactional
void placeOrder(Order o) {
    orderRepo.save(o);                       // 1. database write
    kafka.send("orders", new OrderPlaced(o));  // 2. publish to the broker
}
```

Two different systems, no shared transaction: the **dual write**. Failure cases:

| Crash/failure point | Result |
|---|---|
| Between 1 and 2 (or the broker is down) | Order saved, **event never sent**: inventory never reserves stock; the system is permanently inconsistent |
| Send happens first, then the DB commit fails | Event sent for an order that **doesn't exist**: a phantom |
| `kafka.send` inside the transaction succeeds, commit rolls back | Same phantom |
| Send after commit and the process dies before it | Event lost |

You can't make "write database and publish to a broker" atomic with ordinary tools (two-phase commit across a database and a broker is fragile and rarely supported). The standard solution sidesteps it.

### The transactional outbox

Write the **event as a row in the same database, in the same transaction** as the business change. A separate process later reads those rows and publishes them:

```
┌────────────── one local ACID transaction ──────────────┐
│ INSERT INTO orders (...)                                │
│ INSERT INTO outbox (id, aggregate, type, payload, ...)  │
└─────────────────────────────────────────────────────────┘
                         │ commit
                         ▼
        relay: SELECT unsent rows → publish to broker → mark sent
```

```sql
CREATE TABLE outbox (
    id          uuid PRIMARY KEY,                 -- also the event id consumers de-duplicate on
    aggregate   text        NOT NULL,             -- e.g. 'order'
    aggregate_id text       NOT NULL,             -- used as the partition key (ordering per order)
    type        text        NOT NULL,             -- 'OrderPlaced'
    payload     jsonb       NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now(),
    published_at timestamptz                      -- null until sent
);
CREATE INDEX outbox_unpublished ON outbox(created_at) WHERE published_at IS NULL;
```

```java
@Transactional
void placeOrder(Order o) {
    orderRepo.save(o);
    outbox.save(new OutboxEvent(UUID.randomUUID(), "order", o.id(), "OrderPlaced", toJson(OrderPlaced.of(o))));      // same transaction
}
```

Now the two writes are **atomic**: either the order and its event both exist, or neither. No phantom events, no lost events. The event cannot be "invented" (no order → no row) or lost (no row only if the order is also gone).

### The relay

Something must move rows from the outbox to the broker. Two designs:

**1. Polling publisher** (simple):

```java
@Scheduled(fixedDelay = 200)
void publishPending() {
    List<OutboxEvent> batch = jdbc.sql("SELECT * FROM outbox WHERE published_at IS NULL ORDER BY created_at LIMIT 100 FOR UPDATE SKIP LOCKED").query(OutboxEvent.class).list();
    for (OutboxEvent e : batch) {
        kafka.send(new ProducerRecord<>("orders", e.aggregateId(), e.payload())).get();     // key = aggregate id → per-order ordering
        jdbc.sql("UPDATE outbox SET published_at = now() WHERE id = :id").param("id", e.id()).update();
    }
}
```

`FOR UPDATE SKIP LOCKED` lets several relay instances run without publishing the same row twice at once (the locks lesson's job-queue idiom), though duplicates can still occur on crash.

**2. Change data capture (CDC)** with **Debezium**: it tails the database's write-ahead log and streams new outbox rows to Kafka without polling: lower latency and load, but more infrastructure.

### Delivery semantics

The relay can crash **after publishing but before marking the row as sent**. On restart it publishes again: **at-least-once delivery**. That's why consumers must be idempotent, de-duplicating on the event `id` (previous step). Together:

```
outbox (no lost events) + relay (retries until published) + idempotent consumers (no double effects)  =  effectively exactly-once
```

Ordering: use the aggregate id as the Kafka **partition key** so events about one order stay in order; the relay should publish in `created_at`/sequence order per aggregate. Global ordering is neither needed nor available.

Housekeeping: delete or archive published rows after a retention period (`DELETE ... WHERE published_at < now() - interval '7 days'`, in batches), keep the unpublished index small, alert on **outbox lag** (age of the oldest unpublished row), and handle **poison rows** (a payload the broker rejects) with a retry cap and a dead-letter table so one bad row doesn't block the queue.

### Its mirror: the inbox

For consumers, the same trick in reverse: store the incoming message id (the **inbox** / processed-events table) in the same transaction as the effect (previous step). Together, outbox and inbox give reliable messaging between services that each own their own database.

### Related patterns

| Pattern | Role |
|---|---|
| **Saga** | A long business process across services as a series of local transactions with compensating actions ("refund payment" if shipping fails), coordinated by events (choreography) or an orchestrator |
| **Event sourcing** | The event log *is* the source of truth; the outbox is unnecessary because publishing the log is the write |
| **Listen to yourself** | Publish first, then consume your own event to update the database (inverts the problem; harder to read-your-writes) |
| **Two-phase commit (XA)** | Atomic across resources, but blocking, slow and poorly supported by brokers: avoided |

### When the outbox isn't needed

If losing an event is acceptable (metrics, a "page viewed" analytics ping) a direct, best-effort publish is fine. Use the outbox when the event drives **business correctness**: orders, payments, inventory, notifications that matter, or integrations whose consistency you promise.

### The whole answer, in one minute

> "Retries are unavoidable because a client can't tell whether a timed-out request worked, infrastructure retries silently and brokers deliver at least once, so I make repeats harmless. For writes I require an idempotency key generated once per user action: in one transaction I insert the key and a request hash under a unique constraint, perform the work, store the response, and return that stored response to any repeat, rejecting the same key with a different body; consumers de-duplicate by event id the same way, and I prefer naturally idempotent designs like ledger entries and conditional updates. Publishing an event next to a database write is a dual write that can lose or invent events, so I use a transactional outbox: the event row is written in the same transaction as the data, and a relay, polling with `SKIP LOCKED` or Debezium CDC, publishes it at least once, keyed by aggregate for ordering, with cleanup and lag alerts. At-least-once delivery plus idempotent consumers gives effectively exactly-once behaviour."

### Reading the diagram

Four boxes: `request (key abc)`, `one transaction (order and event)`, `relay (reads outbox)` and `broker (at least once)`. **The commit between the second and third box is the dividing line: before it nothing is promised, after it the event is guaranteed to reach the broker eventually, possibly more than once.** Say what the relay does after a crash between publishing a row and marking it sent, and what protects the consumers from that.

### What an interviewer will push on

*"What is the dual-write problem and how does the outbox fix it?"* "Writing to the database and a broker separately can leave one without the other on a crash. The outbox writes the event into a table in the same local transaction as the business data, and a relay publishes it afterwards, so events are never lost or invented, only possibly delivered more than once."

*"Can you get exactly-once?"* "Not delivery, but exactly-once effect: at-least-once delivery from the outbox plus consumers that de-duplicate on the event id in the same transaction as their change."

> **New words**
> - **Dual write:** updating two systems without a shared transaction.
> - **Transactional outbox:** events stored with the data and published later.
> - **Relay / polling publisher:** the process moving outbox rows to the broker.
> - **CDC (Debezium):** streaming database log changes.
> - **Inbox:** a consumer-side processed-message table.
> - **Saga:** a multi-step process with compensating actions.
> - **Outbox lag:** age of the oldest unpublished event.
> - **Partition key:** decides which Kafka partition a message goes to.

### Check yourself

**1. What failure does publishing to Kafka inside a `@Transactional` method still allow?**
The broker send and the database commit can disagree (event sent but rollback, or commit then crash before sending), so events can be lost or invented.

**2. Why are consumers of an outbox still required to be idempotent?**
The relay may publish a row twice after a crash, so delivery is at least once.
