## 1
### It started as one function call

When a customer places an order, the order service saves it. Then finance needs to raise an invoice, so someone adds a line:

```python
def place_order(order):
    db.save(order)
    billing.create_invoice(order)
```

Reasonable. A month later the warehouse needs to know, so it can pick the items. Then analytics wants it. Then email. Then fraud. Two years on:

```python
def place_order(order):
    db.save(order)
    billing.create_invoice(order)
    warehouse.reserve(order)
    analytics.record(order)
    email.send_confirmation(order)
    fraud.score(order)
    loyalty.add_points(order)
```

### Now it is Black Friday, and analytics is slow

Follow one customer's checkout.

1. The order is saved. 10 ms.
2. Invoice created. 80 ms.
3. Stock reserved. 60 ms.
4. **`analytics.record` hangs**, because the analytics database is running a huge report. 30 seconds, then a timeout.
5. The exception propagates. **The customer sees "Something went wrong."**

But the order *was* saved, the invoice *was* raised and the stock *is* reserved. The email, the fraud check and the points never happened. The customer presses Buy again and now there are two orders.

**A dashboard nobody was looking at took down checkout.**

### Three separate things are wrong

- **Availability is multiplied.** Checkout now works only if all seven systems work. If each is up 99.5% of the time, all seven are up about **96.5%** of the time. That is roughly 25 hours a month when you cannot take orders.
- **Latency is added up.** The customer waits for the sum of all seven calls, including six they do not care about.
- **The order team owns everybody's integration.** When a new machine learning team wants order data, they file a ticket, wait for the order team to add an eighth line and hope the deploy goes well. The order service knows about every system in the company.

### Look at the direction of the knowledge

The order service is saying: *"Billing, do this. Warehouse, do that."* It issues commands to each.

But what actually happened is simpler. **An order was placed.** That is a fact. Who cares about that fact, and what they do about it, is their business.

So invert it. The order service announces, once, to nobody in particular:

```json
{
  "type": "OrderPlaced",
  "order_id": "5513",
  "customer_id": "7",
  "total": 4000,
  "at": "2026-12-17T19:04:11Z"
}
```

and each interested system listens and reacts. This is **publish and subscribe**, pub/sub.

### "Isn't this just the queue from the last lesson?"

Nearly, and the difference is the point. In a work queue, **each message is taken by one worker and then deleted.** That is right for "transcode this video": you want it done once.

Here, billing **and** the warehouse **and** analytics each need to see **every** order. If they all read from one queue, each order would go to just one of them. We need something where one message can be read by many independent readers, and that is what the next step builds.

### What should stay a direct call

Not everything becomes an event. If checkout cannot proceed without the answer, such as *was the card charged?*, that remains a synchronous call. **The test: does the user's response depend on the result?** Loyalty points: no. Payment: yes.

### Reading the diagram

The order service on the left, and three interested groups on the right: billing, warehouse and analytics. In today's world there would be an arrow from the service to each. We are about to put one thing in the middle instead.

### What an interviewer will push on

*"What's the downside of going event-driven?"* Have one ready, because enthusiasm without cost is a warning sign: the system is eventually consistent, so the invoice may not exist for a second after the order does, and it is harder to follow what happens to a request, since the flow is no longer in one stack trace. You need tracing and good event schemas.

> **New words**
> - **Event:** a record that something happened, such as an order being placed.
> - **Publisher / subscriber:** the system that announces events / a system that receives and reacts to them.
> - **Coupling:** how much one component depends on the details or availability of another.

### Check yourself

**1. A request calls five services in sequence, each available 99% of the time. Roughly how available is the request?**
About 95%, which is 0.99 multiplied by itself five times.

**2. "Charge the card" and "add loyalty points". Which could become an event handler?**
Loyalty points. Checkout needs to know whether the charge succeeded before it can answer the customer.

## 2
### The data structure: a file you only add to

The thing in the middle is almost disappointingly simple. It is a **log**: a list of records, where new ones are added at the end and nothing already written is ever changed.

```
topic: orders

  0     1     2     3     4     5     6
┌─────┬─────┬─────┬─────┬─────┬─────┬─────┐
│5507 │5508 │5509 │5510 │5511 │5512 │5513 │  ← new events
└─────┴─────┴─────┴─────┴─────┴─────┴─────┘    go here
```

Each record has a number, its **offset**: 0, 1, 2 and so on. A named log like this is called a **topic**. This is the central idea of Apache Kafka, and of similar systems such as Amazon Kinesis and Redpanda.

### Publishing

The order service does one thing:

```python
producer.send(
    "orders",
    key=order.customer_id,
    value=event_json,
)
```

The event is appended at offset 7 and the producer is **done.** It takes a few milliseconds. It does not know or care whether zero or twelve systems will read it.

### Reading

A consumer does not take anything out. **It keeps a bookmark.**

Billing's bookmark says 5, meaning "I have handled everything before offset 5". It asks for what comes next, gets events 5 and 6, raises two invoices and moves its bookmark to 7. **The events are still in the log, untouched.**

The warehouse has its own bookmark. Analytics has its own. Three readers, one copy of the data, no interference.

### A newspaper, not a letter

That is the cleanest way to hold the difference from a work queue.

| | Work queue | Log |
|---|---|---|
| Like | A letter in a tray | A newspaper archive |
| After one reader takes it | **It is gone** | It is still there |
| Ten interested readers | Each message reaches one of them | **Each reader sees every message** |
| Who tracks progress | The queue | **Each reader, with a bookmark** |
| A reader added next year | Sees only new messages | **Can read from the beginning** |
| Natural for | Jobs: "do this once" | Facts: "this happened" |

### How long is it kept?

Not for ever by default. A topic has a **retention** setting, commonly 7 days: events older than that are deleted, **whether or not anyone has read them.** That has a consequence worth saying aloud: if a consumer is broken for eight days and retention is seven, it has lost data. So alert on how far behind each consumer is.

### Why it is so fast

A single Kafka cluster can take millions of events a second, and the reasons follow from the data structure:

- **Appending to the end of a file is a sequential write**, the thing disks are best at, as in the storage engines lesson.
- **Reading is sequential too**, and recent events are usually still in memory.
- **The broker keeps almost no state per message.** It does not track who has seen what. A bookmark per reader is a single number.
- **Messages are batched and compressed** between producer, broker and consumer.

### And why it is safe

The log is replicated. Each topic's data is copied to typically three machines, and with `acks=all` a producer is told "written" only once the in-sync copies have it. A broker can die without losing events, for the same reasons as in the replication lesson.

### Black Friday, again

Replay the incident from the previous step.

1. Customer presses Buy. Order saved, event appended. **Checkout responds in 20 ms.**
2. Billing raises the invoice half a second later.
3. The warehouse reserves stock.
4. **Analytics is stuck on its report.** Its bookmark stops moving.
5. Forty minutes later the report finishes. Analytics resumes from its bookmark and processes everything it missed.

The customer noticed nothing. Analytics lost nothing. **A slow reader affects only itself.**

### Reading the diagram

One arrow from the order service into the topic, labelled "append", and three arrows out, to billing, warehouse and analytics. Count the arrows that would need to change if a fourth team wanted order events: none on the left, one on the right.

### What an interviewer will push on

*"A new fraud team wants to train on the last six months of orders. Can they read them from Kafka?"* Only if retention is that long. With 7-day retention, no. Point them at the database or a data lake that has been archiving the topic. Kafka is usually the recent history and not the permanent record.

> **New words**
> - **Log:** an append-only, ordered sequence of records.
> - **Topic:** a named log of related events.
> - **Offset:** the position of a record in the log.
> - **Broker:** a server that stores and serves the log.
> - **Retention:** how long records are kept before being deleted.

### Check yourself

**1. Billing reads event 12. Can the warehouse still read event 12?**
Yes. Reading does not remove anything. Each reader has its own bookmark.

**2. A consumer was down for 10 days and the topic keeps events for 7. What happened?**
Roughly the first three days of events it missed were deleted before it read them. It has a gap and must be backfilled from another source.

## 3
### Two questions that sound alike

Now that many systems read the same log, two different needs appear, and Kafka answers both with one concept.

**Need 1: different systems must each see every event.** Billing and the warehouse both need order 5513.

**Need 2: one system may need several machines to keep up.** Billing gets 3,000 orders a second and one server can raise 1,000 invoices a second. Billing wants to run three servers, and **each order should be invoiced by only one of them.**

The first says "give everyone a copy". The second says "split the work". They sound contradictory.

### The answer: consumer groups

A **consumer group** is a name that a set of consumers share. And the rule is:

> **Every group receives every event. Within a group, each event goes to one member.**

So billing's three servers all say "I am in group `billing`", and the warehouse's two servers say "I am in group `warehouse`".

```
topic orders:  ... 5511  5512  5513 ...

group billing     server b1  ← 5511
                  server b2  ← 5512
                  server b3  ← 5513

group warehouse   server w1  ← 5511, 5513
                  server w2  ← 5512
```

Order 5513 is invoiced once, by b3, and picked once, by w1. **Between groups it behaves like pub/sub. Inside a group it behaves like a work queue.**

### Each group has its own bookmark

Progress is tracked per group, so at one moment you might see:

| Group | Has processed up to | Latest event | Behind by |
|---|---|---|---|
| billing | 1,204,880 | 1,204,912 | 32 events, about a second |
| warehouse | 1,204,905 | 1,204,912 | 7 events |
| analytics | 1,183,300 | 1,204,912 | **21,612 events, about 2 hours** |

Analytics is two hours behind and **this has no effect on the other two.** The gap between the latest event and a group's bookmark is called **consumer lag**, and it is the single most important thing to monitor on a system like this.

### Replay, the superpower

Because events stay in the log and progress is just a number, **you can move the number back.** This is more useful than it first sounds. Three real situations:

**A bug.** Billing shipped a release on Monday that calculated tax wrongly, and it was found on Wednesday. Fix the code, set the group's offset back to Monday morning and **reprocess three days of orders.** With direct calls, those events would simply be gone.

**A new system.** The search team builds an order search next spring. They create a group `search`, **start it at the oldest available event** and build their index from history. Nobody on the order team does anything.

**A rebuild.** A derived database is corrupted. Drop it, rewind and let it rebuild itself.

```bash
kafka-consumer-groups.sh --group billing \
  --topic orders --reset-offsets \
  --to-datetime 2026-12-14T00:00:00.000 --execute
```

### Replay has a sharp edge

Reprocessing three days of orders through billing is good. Reprocessing three days of orders through the **email** group sends every customer their confirmation again.

So before rewinding any group, ask: **which of its effects are safe to repeat?** Writing a row keyed by order id is safe. Sending a message to a human is not, unless the handler records what it has already sent.

### When a member dies

One more thing the group does for you. If b2 crashes, the group notices and **redistributes its share of the work to b1 and b3.** When b2 comes back, it is given work again. This is called a rebalance. Processing pauses briefly while it happens, and b2's last few events may be handled a second time by whoever takes over.

### Reading the diagram

Three groups on the right, each labelled with where it has got to. Billing and warehouse are at offset 5. Analytics is marked two hours behind. All three arrows come from the same topic, and nothing is wrong with this picture: **different positions are the normal state.**

### What an interviewer will push on

*"Two teams both set their consumer group id to 'consumer'. What happens?"* A lovely question. They have accidentally joined the same group, so the events are split between them and **each team sees about half the orders**, with no error anywhere. Group ids must be unique per application.

> **New words**
> - **Consumer group:** a set of consumers that share the work of reading a topic. Each group independently receives all events.
> - **Consumer lag:** how far a group's position is behind the newest event.
> - **Replay:** reprocessing past events by moving a group's offset back.
> - **Rebalance:** redistributing partitions among the members of a group when members join or leave.

### Check yourself

**1. A topic receives 1,000 events. Group A has 4 consumers and group B has 1. How many events does each group process?**
Each group processes all 1,000. In A they are split among the four. In B the one consumer handles them all.

**2. You want to rebuild a search index from the last week of events without affecting billing. How?**
Use a separate consumer group for search and start it from a week ago. Offsets are per group, so billing is untouched.

## 4
### One log cannot be on one machine

We have been drawing a topic as a single line of events. A single line lives on a single broker and can be read in order by a single consumer, which caps everything at what one machine can do. So a topic is split into several logs, called **partitions.**

```
topic orders, 3 partitions

partition 0:  [5508] [5511] [5514] ...
partition 1:  [5509] [5512] [5515] ...
partition 2:  [5510] [5513] [5516] ...
```

Each partition is an independent append-only log with its own offsets, and they can live on different brokers. This is sharding, applied to a log.

### And with that, you lose something

**Events are ordered within a partition, and there is no order between partitions.** Three partitions are read by three consumers at three different speeds.

See why that matters. Order 5513 generates three events:

```
OrderPlaced     5513
OrderPaid       5513
OrderCancelled  5513
```

If these land in three different partitions, the warehouse might process **Cancelled first and Placed last.** It cancels an order it has never heard of, does nothing, and then ships a cancelled order to a customer.

### The key puts it right

Every event is published with a **key**, and the partition is chosen by hashing it:

```
partition = hash(key) % number_of_partitions
```

Same key, same partition, always. So if all events for order 5513 are published with key `5513`, **they go to the same partition and are read in the order they happened.**

```python
producer.send("orders", key=order.id, value=event)
```

Events for *different* orders may still be processed in any order, and that is fine. Nobody cares whether 5513 is picked before 5514.

### Choosing the key

The rule: **the key is the thing whose events must stay in order.**

| Requirement | Key |
|---|---|
| Events for one order in sequence | `order_id` |
| All of a customer's activity in sequence | `customer_id` |
| Messages in one chat in sequence | `conversation_id` |
| Position updates from one truck in sequence | `truck_id` |
| No ordering needed at all | No key. Events spread evenly |

Notice the first two are different choices. Keying by customer also keeps each order's events in order, since they share the customer, but it makes partitions lumpier if some customers are huge. **Pick the narrowest key that still gives you the ordering you need.**

### The same trap as sharding

A key with a very popular value makes a **hot partition.** Key order events by `seller_id` and one seller doing 40% of sales puts 40% of the traffic on one partition, read by one consumer, which falls behind while the others idle. Choose keys with many distinct values that are used roughly evenly. `country` is a classic bad one.

### Partitions cap your parallelism

Inside a consumer group, **each partition is read by exactly one member.** That is how order is preserved. It has a blunt consequence:

| Partitions | Consumers in the group | What happens |
|---|---|---|
| 12 | 3 | Each reads 4 partitions |
| 12 | 12 | Each reads 1. Maximum parallelism |
| 12 | 20 | **12 work and 8 sit idle** |

So if you might one day need 30 consumers, a topic with 3 partitions is a problem. Size partitions for the parallelism you expect in a couple of years.

### "Then create 10,000 partitions"

Each partition is files, memory and replication traffic, and more of them make failovers slower. And **adding partitions later is disruptive for keyed topics**: the `% number_of_partitions` changes, so a key can move to a new partition and its events are briefly out of order. A few tens of partitions is a common starting point for a busy topic.

A rough sizing calculation is enough for an interview: if you need 30,000 events a second and one consumer handles 2,000, you need at least 15 partitions. Say 24, for headroom.

### Reading the diagram

The producer is labelled with its key. Events flow into a topic that is now several logs side by side. Pick one customer in your head and follow their events: they all take the same lane.

### What an interviewer will push on

*"We need all events in the topic processed in strict global order."* One partition gives you that, and limits you to one consumer at a time, so check the requirement. It is almost always "in order **per account**" or "per order", which partitioning by key provides while staying parallel.

> **New words**
> - **Partition:** one of the independent logs that make up a topic. Ordering is guaranteed only within a partition.
> - **Message key:** the value hashed to choose an event's partition.
> - **Hot partition:** a partition receiving much more traffic than the others.

### Check yourself

**1. A topic has 6 partitions and you scale a consumer group from 6 to 12 pods to clear lag. Does it help?**
No. Only 6 can be assigned a partition. The other 6 are idle.

**2. Account events are published with no key and balances are sometimes wrong. Why?**
Events for one account are spread over partitions and processed out of order, so a withdrawal can be applied before the deposit that funded it. Key by account id.

## 5
### The crash, one more time

A billing consumer reads an event, raises an invoice and needs to move its bookmark forward, which is called **committing the offset.** Those are two separate actions, and the process can die between them. The order in which you do them decides what kind of failure you get.

### Option 1: commit first, then work

```
1. read event 42
2. commit offset 43      "done with 42"
3. 💥 crash
4. raise invoice         never happens
```

On restart, billing begins at 43. **Event 42 is never processed.** That order is never invoiced, and nothing anywhere reports a problem. This is **at-most-once.**

### Option 2: work first, then commit

```
1. read event 42
2. raise invoice         ✓
3. 💥 crash
4. commit offset 43      never happens
```

On restart, the bookmark still says 42, so **event 42 is processed again. A second invoice is raised.** This is **at-least-once.**

A missing invoice that nobody knows about is far worse than a duplicate you can prevent, so **option 2 is the default choice.** Which leaves us with preventing the duplicate.

### Make the handler idempotent

Give the database a way to notice:

```python
def handle(event):
    with db.transaction() as tx:
        tx.execute(
            """INSERT INTO invoices (order_id, amount)
               VALUES (%s, %s)
               ON CONFLICT (order_id) DO NOTHING""",
            (event.order_id, event.total))
    consumer.commit()
```

With a unique constraint on `order_id`, the second run of event 42 inserts nothing. Crash wherever you like, restart as many times as you like, **there is exactly one invoice for order 5513.**

### So what is "exactly-once"?

It is worth being precise, because it is a favourite interview probe.

- **Delivery** exactly once, over a network with crashes, is not something you can have. A message may always need to be resent.
- **Processing effects** exactly once is very achievable: at-least-once delivery plus an idempotent handler, as above.
- **Kafka transactions** can make "read from topic A, write to topic B and commit the offset" one atomic step, **within Kafka.** That is real and useful for stream processing. It does not extend to your email provider.

The sentence to have ready: *"Exactly-once is an end-to-end property. I get it by making the consumer idempotent."*

### The other end has the same problem

There is a mirror-image bug on the producer side, and strong candidates raise it unprompted:

```python
db.save(order)                  # 1
producer.send("orders", event)  # 2  ... what if this fails?
```

If the process dies between 1 and 2, **the order exists and no event was ever published.** Billing will never hear of it. The standard fix is the **outbox pattern**: write the event into an `outbox` table in the same database transaction as the order, and have a small relay publish rows from that table. It has its own lesson later.

### The event that always fails

One more from the queues lesson, with a twist. If event 42 makes the handler throw every time, a log consumer is in a worse position than a queue worker: **it reads its partition in order, so it is stuck behind 42**, and every later event in that partition waits. The usual answer: retry a few times, then publish the event to a dead-letter topic, commit and move on. Alert on it. If later events for the same key depend on it, you may need to hold those too.

### Queue or log? The decision

You now know both, and choosing between them is a common question.

| Ask | Work queue (SQS, RabbitMQ) | Log (Kafka, Kinesis) |
|---|---|---|
| "Do this job once" | **Natural fit** | Works, more machinery |
| Several systems need every event | Awkward | **Natural fit** |
| Replay last week | No | **Yes** |
| Order per key at high volume | Limited | **Yes** |
| Per-message retry and delay | **Built in** | You build it |
| Operational weight | Low | **Higher** |

Short version: **commands go in a queue, facts go in a log.** "Resize this image" is a command. "An order was placed" is a fact. Many systems use both: a consumer of the order log puts "send this email" jobs on a queue.

### The whole answer in thirty seconds

> "The order service publishes OrderPlaced to a Kafka topic keyed by order id, through an outbox so the write and the event can't diverge. Billing, warehouse and analytics are separate consumer groups, so they fail and scale independently and we can replay. Consumers commit after processing and are idempotent on order id. I'd alert on consumer lag and dead-letter events that fail repeatedly."

### Reading the diagram

The full picture for the last time. Put your finger on each place a crash could happen: in the producer before the append, in a consumer before its work and in a consumer after its work but before its commit. You should be able to say what protects each one.

### What an interviewer will push on

*"Finance says revenue in the analytics dashboard is 0.3% higher than in the orders database."* A classic: the analytics consumer is summing events and at-least-once redeliveries are being counted twice. Deduplicate by event id before aggregating, and add a periodic reconciliation against the source of truth.

> **New words**
> - **Commit (of an offset):** recording that a consumer group has processed events up to a position.
> - **Outbox pattern:** storing outgoing events in the same transaction as the data change, and publishing them afterwards.
> - **Dead-letter topic:** a topic for events that a consumer could not process after retries.

### Check yourself

**1. A consumer commits its offset before writing to the database, and crashes between the two. What is the result?**
The event is skipped permanently. That is at-most-once.

**2. Your consumer sends an SMS and then commits. How do you avoid a second SMS after a crash?**
Record a sent marker keyed by the event or order id, or pass an idempotency key to the SMS provider. Some small window may remain, which you accept knowingly.

**3. "Resize this avatar" and "A user changed their avatar". Queue or log for each?**
The first is a command for one worker: a queue. The second is a fact several systems may care about: a log.
