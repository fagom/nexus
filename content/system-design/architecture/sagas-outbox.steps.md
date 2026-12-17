## 1
### One click, three databases

A customer presses **Place order** on a pair of concert headphones. For that click to be done properly, three things must happen:

1. **Orders** records that the order exists
2. **Payments** charges the card ₹12,000
3. **Inventory** reduces the stock from 1 to 0

In a monolith with one database, you know how to write this:

```python
with db.transaction():
    orders.create(order)
    payments.record(order)
    inventory.decrement(order.sku)
```

All three happen or none does. The database guarantees it and you do not think about it again.

### Now they are three services

Your company split them up, for good reasons, and **each service owns its own database.** Orders cannot touch the payments tables. Look at the same code:

```python
orders.create(order)                 # database 1
payments.charge(order)               # database 2, over HTTP
inventory.decrement(order.sku)       # database 3, over HTTP
```

It looks almost identical. **The guarantee is completely gone.** There is no `BEGIN` that reaches into three databases owned by three services.

### Walk through the ways it can stop halfway

This is the exercise the whole lesson is built on. Interrupt it at each point and ask what is true in the world.

| It fails after | State of the world |
|---|---|
| Nothing has run | No order. Fine |
| Order created, charge fails | **An order nobody paid for.** It sits there looking real |
| Order created, card charged, inventory fails | **The customer has paid ₹12,000 for headphones we cannot give them** |
| All three done, the reply to the customer is lost | Everything worked, **the customer sees an error and clicks again** |
| Card charged, **we get a timeout** and do not know whether it was | **We do not even know which row of this table we are in** |

And "fails" here includes the most mundane event there is: **your process is restarted by a deploy between line 2 and line 3.** At any real volume, every row of that table will happen.

### "Use a distributed transaction"

There is a textbook protocol for this, **two-phase commit.** A coordinator asks all three "can you commit?", and if all say yes, tells all three "commit". It is worth knowing why it is rarely used between services:

- Each participant **holds locks** from the moment it says yes until the decision arrives. One slow service freezes rows in all of them.
- If the **coordinator dies** between the two phases, participants can be stuck, unable to commit or roll back.
- **External systems do not take part.** Stripe will not prepare a charge and wait for your coordinator.
- It couples everyone's availability: all must be up for anyone to proceed.

### So the approach changes

If we cannot make the three steps atomic, we do something more humble:

1. **Make sure that once a step is done, the next step will definitely be attempted**, even through crashes. That is the **outbox**, steps 2 and 3.
2. **Make sure that if a later step cannot succeed, the earlier ones are undone by new actions.** That is a **saga**, steps 4 and 5.

The goal is not that the system is never halfway. It will be, for a few seconds, many times a day. **The goal is that it never stays halfway.**

### Reading the diagram

Orders with its own database, and the arrow between them labelled "one transaction": that guarantee we still have, inside one service. Payments and inventory sit separately, and no such label reaches them. Note that payments is marked "authorise / void". That pair of verbs will turn out to matter.

### What an interviewer will push on

*"You have order, payment and inventory services. How do you keep them consistent?"* Lead with the constraint: there is no cross-service transaction, so I'd use local transactions coordinated by a saga, with an outbox for reliable messaging and idempotent handlers. And add that if they must change together constantly, I'd question whether they should be separate services.

> **New words**
> - **Local transaction:** a transaction within a single database.
> - **Distributed transaction:** an attempt to commit changes across several databases atomically.
> - **Two-phase commit (2PC):** a protocol in which a coordinator first asks all participants to prepare and then tells them to commit.

### Check yourself

**1. The charge succeeds and the process is restarted before the inventory call. Without any special design, what happens next?**
Nothing. No component knows that a step remains. The customer is charged and no stock is reserved until someone notices.

**2. Why is two-phase commit a poor fit when one participant is a payment provider?**
The provider will not take part in your protocol or hold a prepared charge open for your coordinator.

## 2
### Zoom in on two lines

Before coordinating three services, there is a problem inside **one** of them that has to be solved, and it is subtler than it looks.

The order service needs to do two things: save the order and tell the rest of the company about it, by publishing an event to Kafka. So someone writes:

```python
def place_order(order):
    db.insert(order)                          # 1
    broker.publish("OrderPlaced", order)      # 2
```

Payments listens for `OrderPlaced` and charges the card. It passes review. It works in every test.

### Kill the process between them

1. Line 1 runs. **The order is committed.** It is in the database, for ever.
2. A deploy restarts the pod. Or it runs out of memory. Or the broker is unreachable for three seconds and line 2 throws.
3. **Line 2 never happens.**

Now look at the company:

- The orders database says there is an order.
- Payments never heard of it, so **nobody is charged.**
- Inventory never heard of it, so nothing is reserved. The warehouse never ships.
- **The customer has a confirmation page and will wait for headphones that are never coming.**
- And there is **no error anywhere to find.** The insert succeeded. Nothing failed to parse. A thing simply did not occur.

At 100,000 orders a day, even a one-in-ten-thousand crash in that gap is **ten lost orders a day.**

### "Then publish first, save second"

The natural reaction. Swap the lines:

```python
broker.publish("OrderPlaced", order)      # 1
db.insert(order)                          # 2
```

Kill it in the middle again. The event is out. **Payments charges the customer ₹12,000.** Then the insert fails, or never runs. **We have taken money for an order that does not exist in our database.** This is worse.

### "Then catch the exception and retry"

```python
db.insert(order)
for attempt in range(5):
    try:
        broker.publish("OrderPlaced", order)
        break
    except BrokerError:
        sleep(2 ** attempt)
```

This helps with a brief broker outage. **It does nothing for the crash**, because a killed process does not run its except blocks. The list of "things left to do" was in memory and died with it.

### "Then publish inside the database transaction"

```python
with db.transaction():
    db.insert(order)
    broker.publish("OrderPlaced", order)
```

It looks atomic and is not. The broker is not part of the transaction. If the publish succeeds and **the commit then fails**, the event is out for an order that was rolled back. And there is a quieter bug: a fast consumer can receive the event and query for the order **before** the commit has happened, and find nothing.

### Name it

All four attempts fail for one reason. **You are writing to two different systems, and there is no operation that does both or neither.** This is the **dual write problem.**

Once you know the shape, you will see it in a great many ordinary codebases:

| Code | The gap |
|---|---|
| Save user, then send welcome email | User exists, no email, ever |
| Update product, then update search index | Search shows the old price indefinitely |
| Delete row, then delete file from S3 | An orphaned file, possibly personal data |
| Update database, then invalidate cache | A stale value served until the TTL |

For some of those, the consequence is mild and a periodic repair job is enough. For "an order was placed", it is not.

### The insight that solves it

Look at what we can do reliably: **write several rows to one database in one transaction.** That is atomic.

So what if the *intention to publish* were also a row in that database? That is the next step, and it is a short one.

### Reading the diagram

An event bus has appeared, next to the orders database. The order service now has two places to write, and the whole step is about the space between those two arrows.

### What an interviewer will push on

*"Spot the bug"*, followed by save-then-publish code on a whiteboard. They want the phrase dual write, the crash scenario in one sentence and the fix. Volunteer why reversing the order is worse.

> **New words**
> - **Dual write:** writing to two separate systems as two steps, with no atomicity between them.
> - **Message broker:** a system that receives published messages and delivers them to subscribers, such as Kafka or RabbitMQ.

### Check yourself

**1. Code saves a user and then calls the email provider. The pod is killed between the two. How would anyone find out?**
They probably would not. No error was recorded. It surfaces when the user complains, which is what makes dual writes insidious.

**2. Why doesn't wrapping the publish inside the database transaction fix it?**
The broker does not roll back with the transaction. A failed commit after a successful publish leaves an event for data that does not exist.

## 3
### Write the message down in the database

The trick is almost embarrassingly simple once stated. Add a table:

```sql
CREATE TABLE outbox (
  id         bigserial   PRIMARY KEY,
  event_type text        NOT NULL,
  payload    jsonb       NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  sent_at    timestamptz
);
```

And change `place_order` so that **instead of publishing the event, it inserts it**, in the same transaction as the order:

```python
def place_order(order):
    with db.transaction():
        db.insert("orders", order)
        db.insert("outbox", {
            "event_type": "OrderPlaced",
            "payload": order.to_json(),
        })
```

Both rows are in one database. **Both commit or neither does.** There is no longer a moment at which the order exists and the intention to announce it does not.

### Then something else does the publishing

A separate, small process called the **relay** has one job: move rows from the outbox to the broker.

```python
while True:
    rows = db.query(
        "SELECT * FROM outbox WHERE sent_at IS NULL "
        "ORDER BY id LIMIT 100")
    for row in rows:
        broker.publish(row.event_type, row.payload,
                       id=row.id)
        db.execute(
            "UPDATE outbox SET sent_at = now() "
            "WHERE id = %s", row.id)
    if not rows:
        sleep(0.2)
```

It works like an out-tray in an office. You do not run to the post office after writing each letter. You put it in the tray, and someone whose job it is takes the tray down.

### Now kill it everywhere

This is the satisfying part. Take each crash point and see what happens.

| Crash | On restart | Outcome |
|---|---|---|
| Before the transaction commits | Neither row exists | **No order, no event.** Consistent |
| Just after it commits | Both rows exist | **The relay finds the row and publishes it** |
| Relay, before publishing | Row still unsent | It publishes it |
| Relay, after publishing and **before marking it sent** | Row still unsent | **It publishes it again. A duplicate** |
| Broker is down for an hour | Rows accumulate | All are published when it returns. **Orders kept being taken throughout** |

Every row ends well except the fourth, which deserves a look.

### At least once, so consumers must dedupe

The relay can publish the same event twice. That cannot be fully closed, since publishing and marking as sent are themselves a dual write. But notice what we have done: **we exchanged "an event can be silently lost", which is very hard to fix, for "an event can arrive twice", which is easy to fix.**

The consumer checks the event's id:

```python
def on_order_placed(event):
    with db.transaction() as tx:
        fresh = tx.execute(
            "INSERT INTO processed_events (id) VALUES (%s) "
            "ON CONFLICT DO NOTHING", event.id)
        if fresh.rowcount == 0:
            return                   # already handled
        tx.insert("charges_to_make", event.order_id)
```

The second delivery does nothing.

### The other way to run the relay

Polling a table is simple and adds perhaps a few hundred milliseconds. At higher volume, teams use **change data capture**: a tool such as Debezium reads the database's own replication log, sees the insert into the outbox the moment it commits and publishes it. The diagram labels the relay CDC. The application code is the same either way.

### Practical details

- **Order.** Events for one order should be published in order. One relay reading by id, publishing with the order id as the Kafka key, gets you that. With concurrent transactions, ids can commit slightly out of sequence, which CDC avoids by reading in commit order.
- **Cleanup.** Delete or partition away sent rows, or the outbox becomes your largest table.
- **Monitoring.** Alert on the **age of the oldest unsent row.** If the relay dies, orders still succeed and nothing downstream happens, so this graph is how you find out.
- **Payload.** Put what consumers need into the event. It is a contract, so version it like an API.

### Reading the diagram

Three changes: the orders DB is now "+ outbox table", a new box "outbox relay (CDC)" reads from it and only the relay has an arrow to the event bus. **The order service no longer talks to the broker at all.**

### What an interviewer will push on

*"Does the outbox give you exactly-once delivery?"* No. It gives at-least-once: the relay can crash after publishing and before recording that it did. Combined with consumers that deduplicate on the event id, you get exactly-once effects. That two-part answer is the right one.

> **New words**
> - **Outbox pattern:** writing outgoing messages to a table in the same transaction as the business data, and publishing them from there.
> - **Relay:** the process that reads the outbox and publishes its rows.
> - **Change data capture (CDC):** reading a database's log of changes to produce a stream of events.

### Check yourself

**1. The broker is down for 30 minutes. Can customers place orders?**
Yes. Orders and their outbox rows commit to the database. The events are published when the broker returns.

**2. The relay is silently dead. What is the symptom, and which metric catches it?**
Orders succeed and nothing downstream happens. Alert on the age of the oldest unpublished outbox row.

## 4
### A series of small transactions with a plan

We can now rely on a message being delivered. So we can build the full flow out of **local transactions, one per service, each triggering the next.** That is a **saga.**

For our headphones:

```
1. orders      create order, status = PENDING
2. payments    charge ₹12,000
3. inventory   reserve 1 × headphones
4. orders      mark order CONFIRMED
```

Each line is an ordinary transaction in one service's own database. What makes it a saga is that **something keeps track of where we are**, so that the next line happens, and so that if a line fails the right thing happens instead.

There are two ways to organise "something keeps track".

### Way 1: choreography

Nobody is in charge. **Each service reacts to the previous one's event.**

```
orders     ── OrderPlaced ──▶     payments hears it, charges
payments   ── PaymentTaken ──▶    inventory hears it, reserves
inventory  ── StockReserved ──▶   orders hears it, confirms
```

Like dancers who each know their cue. It needs no extra component and for two or three steps it is pleasant.

Then it grows. Add fraud checking, loyalty points and gift wrap. Six months later someone asks **"why is order 5513 stuck?"**, and the answer requires reading six services' logs and reconstructing a flow **that is not written down anywhere.** It exists only as the sum of everybody's event handlers.

### Way 2: orchestration

One component is in charge. **An orchestrator tells each service what to do and remembers the answer.**

```
orchestrator ── "charge 5513"   ──▶ payments
             ◀── "charged"      ───
orchestrator ── "reserve 5513"  ──▶ inventory
             ◀── "reserved"     ───
orchestrator ── "confirm 5513"  ──▶ orders
```

Like a wedding planner with a clipboard. The flow is in one place and reads like the business process:

```python
def place_order_saga(order):
    run(payments.charge,     order, undo=payments.refund)
    run(inventory.reserve,   order, undo=inventory.release)
    run(orders.confirm,      order)
```

### The state is the important part

The orchestrator's progress must survive **its own** crashes, so it lives in a table:

```
saga_id | order | step              | status
   771  | 5513  | inventory.reserve | waiting
   772  | 5514  | payments.charge   | waiting
   773  | 5515  | -                 | completed
```

If the orchestrator is restarted, it reads the table and continues. 5513 was waiting on inventory, so it asks inventory again, with the same idempotency key, in case the first request did arrive. And "why is 5513 stuck?" is now **one SELECT.**

You do not have to build this from nothing. Temporal, AWS Step Functions and similar workflow engines exist to do exactly this.

### Choosing

| | Choreography | Orchestration |
|---|---|---|
| Who knows the whole flow | Nobody | The orchestrator |
| Extra component | No | Yes |
| "Where is this order?" | Search many logs | **One query** |
| Adding a step | Change event wiring across services | **Edit the orchestrator** |
| Good for | 2 or 3 steps, independent reactions | **4+ steps, money, anything with compensation** |

A useful way to say it: **choreography for notifications, orchestration for transactions.** "When an order is placed, send a thank-you email" is a fine event reaction. "Take money and then stock, and give the money back if there is none" wants someone in charge.

### Order the steps with care

One design choice inside the saga matters a great deal: **which step goes first.** Two guidelines:

- Put steps that are **likely to fail early**, so there is less to undo.
- Put steps that are **hard or impossible to undo late.** Sending a parcel goes last.

With cards there is a neat option. Payment providers let you **authorise**, which places a hold on the money, and **capture** later, which takes it. So: authorise, reserve stock, then capture. If there is no stock, you **void** the hold and the customer was never charged at all. That is what the label "authorise / void" on the payments box has been hinting at.

### Reading the diagram

A new box: saga orchestrator. Arrows from it go to payments and to inventory, and one goes back to orders, labelled **compensate.** That label is the last step of the lesson.

### What an interviewer will push on

*"Your orchestrator called payments and timed out. What now?"* The outcome is unknown. Retry with the same idempotency key, or query payments for the status of that key. Do not start compensating on a timeout alone, since the charge may have succeeded.

> **New words**
> - **Saga:** a business operation implemented as a sequence of local transactions, with compensating actions for failures.
> - **Orchestration / choreography:** a central coordinator directs the steps / each service reacts to the previous one's events.
> - **Authorise / capture / void:** place a hold on a card / take the held money / release the hold.

### Check yourself

**1. A six-step checkout with refunds on failure. Choreography or orchestration?**
Orchestration. With that many steps and compensations, you want the flow and its state in one place.

**2. Why authorise the card before reserving stock and capture it after?**
If the stock reservation fails, the hold can be voided. The customer is never actually charged, so no refund is needed.

## 5
### The last headphones are gone

Run the saga on the day it matters. There was one pair left.

1. **Orders**: order 5513 created, PENDING ✓
2. **Payments**: ₹12,000 charged ✓
3. **Inventory**: reserve 1 pair → **FAILED. Someone else bought them four seconds ago.**

In a database transaction, this is where you would say `ROLLBACK` and steps 1 and 2 would never have happened. **But they did happen.** They are committed, in other services' databases. The customer's bank has already texted them.

### You cannot undo. You can do the opposite.

A saga's answer is a **compensating action**: a new operation that cancels out the effect of an earlier one.

Run backwards from the failure:

4. **Payments**: **refund ₹12,000**
5. **Orders**: **mark 5513 CANCELLED**, reason: out of stock
6. **Email the customer**: "Sorry, those sold out just as you ordered. You've been refunded."

Note the word *mark* in 5. We do not delete the order. It happened, and support will want to see that it happened.

### Every step needs its partner designed

When you design a saga, you write this table. It is a good thing to draw in an interview.

| Step | Compensating action | Notes |
|---|---|---|
| Authorise card | Void the hold | Invisible to the customer. The best kind |
| Charge card | **Refund** | Visible, takes days to appear, may cost a fee |
| Reserve stock | Release the reservation | Easy |
| Create order | Mark cancelled | Keep the record |
| **Send confirmation email** | **None.** You cannot unsend | So send it **after** the last step that can fail |
| **Hand parcel to courier** | A return, which is a whole other process | **Last of all** |

The last two rows are why step ordering matters: **do the irreversible things once nothing else can go wrong.** The point after which the saga will only go forward is sometimes called the pivot.

### Everything must be safe to repeat

The orchestrator will retry. It may crash after sending "refund" and before recording that it did, and send it again on restart. **A refund that runs twice is ₹12,000 of your money.** So every step and every compensation carries an idempotency key:

```python
payments.refund(
    charge_id=charge.id,
    idempotency_key=f"saga-{saga_id}-refund",
)
```

The second call with that key returns the first call's result and moves no money.

### What if the compensation fails?

The refund call returns a 500. **You do not give up on a compensation**, because giving up means keeping a customer's money for goods they will never receive. Retry with backoff for as long as it takes, and after some attempts, **alert a human** and put the saga in a state called something honest, such as `NEEDS_ATTENTION`. Well-run payment systems have a queue of these and a person who looks at it.

And behind all of it, a **reconciliation job** runs nightly and asks the blunt question: *are there charges with no confirmed order and no refund?* It catches the bugs in everything above.

### Other people can see the middle

Here is the property that most distinguishes a saga from a transaction. **There is no isolation.** Between steps 2 and 4, for a few seconds, the world contains a paid order for headphones that do not exist. A support agent can see it. A revenue dashboard can count it. The customer can refresh and see it.

You design for that:

- **Use honest intermediate states.** `PENDING` until the saga completes, and the UI says "confirming your order" and not "confirmed".
- **Exclude pending from reports** that assume completed sales.
- **Block conflicting actions** on a pending order, such as editing the delivery address while a saga is running.

That first one, a status that admits it is in progress, is sometimes called a semantic lock.

### The answer in thirty seconds

> "I'd use an orchestrated saga. The order is created as pending with an outbox event in the same transaction. The orchestrator authorises the card, reserves stock and then captures, so if stock fails we void the hold and the customer is never charged. Every step is idempotent and saga state is persisted. Failed compensations retry and then alert, and there's a nightly reconciliation between payments and orders. The customer sees 'confirming' until it completes."

### Reading the diagram

The finished flow. Inventory is marked "reserve fails", which is the interesting day. Narrate it with your finger: forward along the arrows until inventory, then back along the compensate arrow. At each point, say what the customer sees.

### What an interviewer will push on

*"Design flight plus hotel booking as a single purchase."* Apply all of it: authorise payment, hold the flight, hold the hotel, confirm both and only then capture. Ask which provider allows free holds or cancellation, since that decides the order, and say what you do if the hotel confirms and the flight then cannot.

> **New words**
> - **Compensating action:** an operation that semantically reverses a completed step, such as a refund.
> - **Pivot:** the step after which a saga is committed to completing and will no longer compensate.
> - **Semantic lock:** an application-level status, such as PENDING, that signals a record is part of an unfinished saga.
> - **Reconciliation:** periodically comparing systems to detect and repair inconsistencies.

### Check yourself

**1. Why is "send the order confirmation email" placed after the inventory reservation?**
An email cannot be compensated. If it were sent first and the reservation failed, the customer would have a confirmation for an order that was cancelled.

**2. A compensating refund fails three times. What should the system do?**
Keep it recorded as outstanding, keep retrying with backoff and alert a person. It must not be silently dropped.

**3. Name one way a saga is weaker than a database transaction.**
It has no isolation: other readers can see the intermediate states while it is running.
