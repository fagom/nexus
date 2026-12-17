## 1
### A notebook you may only write at the bottom of

A hotel reception keeps a book. Every event of the day is written on the next empty line:

```
  0   09:02  room 12 checked in
  1   09:15  room 7 ordered breakfast
  2   09:40  room 12 asked for towels
  3   10:05  room 3 checked out
  4   10:06  room 12 changed to room 15
```

Three rules. **You write only at the bottom. You never change a line. Every line has a number.**

That is a **log**, and it is the entire data structure behind Kafka. This lesson builds a distributed one. You have used Kafka-shaped things as a box in other designs. Here we open the box.

### Why anyone wants one

Suppose an order is placed on a shopping site. Then email must be sent, the warehouse told, the search index updated, analytics fed and fraud checked.

Without a log, the order service calls five systems. **It is slow, it fails if any of the five is down and adding a sixth means changing the order service.**

With a log, the order service **writes one line, "order 8812 placed", and is finished.** The five systems each read the log, at their own speed. One that is down for an hour reads the hour it missed when it returns.

### The vocabulary

- A **producer** appends records
- A **consumer** reads them
- A **topic** is a named log: `orders`
- A topic is split into **partitions**, each of which is an independent log. *Why* comes in step 6. Until then, think about one
- An **offset** is a record's line number within its partition
- A **broker** is a server that stores partitions

```
topic: orders, partition 0

offset   0     1     2     3     4     5     6
       ┌─────┬─────┬─────┬─────┬─────┬─────┬─────┐
       │ 8807│ 8808│ 8809│ 8810│ 8811│ 8812│     │ ◀── next append
       └─────┴─────┴─────┴─────┴─────┴─────┴─────┘
```

**Order is guaranteed within a partition.** A reader sees offset 4 before offset 5, always.

### On disk, it is a file

A partition is stored as **a file that is only ever appended to**, cut into chunks called **segments**, say 1 GB each, so that old data can be deleted a whole file at a time.

```
orders-0/
  00000000000000000000.log     offsets 0 … 4,999,999
  00000000000005000000.log     offsets 5,000,000 … 9,999,999
  00000000000010000000.log     offsets 10,000,000 … (being written)
```

Each file is named after its first offset, so finding offset 7,200,000 means opening the second file. A small index inside locates the position.

### Why this is so fast

A common surprise: **Kafka stores everything on disk and is one of the fastest messaging systems there is.** The explanation is the access pattern.

A disk doing **random** work jumps around: a bit here, a bit there. A disk doing **sequential** work writes one long stream. The difference is enormous.

| | Spinning disk | SSD |
|---|---:|---:|
| Random 4 KB writes | **~1 MB/s** | ~200 MB/s |
| Sequential writes | **~200 MB/s** | ~2,000 MB/s |
| Ratio | **~200×** | ~10× |

A conventional database updates rows in place and maintains B-tree indexes, which is a great deal of random work. **A log only ever does the fast thing.** That single decision, append only, is why the design performs.

### Batch everything

The second half of the speed is on the producer. Sending 10,000 small records as 10,000 requests means 10,000 network round trips and 10,000 disk writes. So **the producer waits a few milliseconds and sends them together**, compressed.

```python
producer = Producer(
    linger_ms=5,               # wait up to 5 ms to fill a batch
    batch_size=256 * 1024,     # or until 256 KB have gathered
    compression="zstd",        # similar records compress very well
)
```

One request, one disk write, perhaps a fifth of the bytes. **5 ms of added latency has bought something like a tenfold increase in throughput.** It is a trade worth naming.

### What a log is not

A scoping note that prevents confusion later. **A log is not a task queue.** In a queue such as SQS, a message is handed to a worker and **deleted when done.** In a log, **reading removes nothing.** Records stay until a retention period passes, say seven days, however many times they have been read. That difference is what makes the next step possible.

### Reading the diagram

Three boxes: **producers** marked *batch + compress*, a **partition leader** and **consumer group A**, with an arrow labelled *fetch.* Follow order 8812: into a batch, onto the end of the leader's file and out to a consumer. Note the direction of the word *fetch*: **consumers pull. The log does not push.**

### What an interviewer will push on

*"How can Kafka be fast if it writes everything to disk?"* Because it only appends. Sequential disk I/O is orders of magnitude faster than random I/O, and producers batch and compress records so each request and disk write carries thousands of them. Contrast with updating rows and indexes in place.

> **New words**
> - **Log:** an append-only sequence of records, each identified by its position.
> - **Offset:** a record's position within a partition.
> - **Segment:** one of the files that a partition's log is split into.

### Check yourself

**1. A producer wrote records at offsets 0 to 99. What offset does the next record get?**
100.

**2. Name the two main reasons an append-only log achieves high throughput.**
It uses sequential disk access, and records are batched so that one request and write carry many records.

## 2
### Who has read what?

The email service and the analytics service both want every order. **How does the log keep track of what each has seen?**

### It doesn't

This is the elegant part. A traditional message broker tracks each message: delivered to whom, acknowledged or not, safe to delete or not. With millions of messages and many consumers, that bookkeeping becomes the hard problem.

A log has a much cheaper answer. **Records are numbered and read in order, so "what have I read?" is a single number.**

```
offset   0     1     2     3     4     5     6     7
       ┌─────┬─────┬─────┬─────┬─────┬─────┬─────┬─────┐
       │     │     │     │     │     │     │     │     │
       └─────┴─────┴─────┴─────┴─────┴─────┴─────┴─────┘
                       ▲                       ▲
                       │                       │
                   analytics: 3            email: 7
```

Email has processed up to 7. Analytics is behind, at 3. **That is the entire state of both consumers**, two integers. It is a bookmark.

### Consumer groups

A set of consumer processes doing the same job together is a **consumer group**, and the offset belongs to the group. *email-service* is one group. *analytics* is another.

A consumer's life is a short loop:

```python
offset = load_offset(group="analytics", partition=0)   # 3
while True:
    records = broker.fetch(partition=0, from_offset=offset)
    for r in records:
        process(r)
    offset = records[-1].offset + 1
    save_offset(group="analytics", partition=0, offset=offset)
```

(Kafka stores those saved offsets in an internal topic of its own. A log, again.)

### What falls out of this

A surprising number of useful features need no code at all:

| You want | You do |
|---|---|
| **A new service** that needs every order | Start a new group. **The log does not change** |
| To survive **an hour of downtime** | Nothing. On restart, the offset is where it was |
| To **reprocess last Tuesday** because of a bug | **Set the offset back** to Tuesday and run again |
| To test a new version on real data | Run it as a second group, alongside |
| To know **how far behind** a service is | Newest offset minus its offset. This is called **lag** |

The third row is the one that changes how teams work. **A bug in analytics is no longer lost data.** Fix the bug, rewind, replay. In a queue that deletes on read, those messages would be gone.

And lag, in the last row, is the single most important thing to alert on for any consumer. *"Email group is 2 million records behind and growing"* tells you almost everything.

### A hundred readers cost about as much as one

The second half of the step is about why reads are cheap, physically.

There is **one copy of the data**, whether it has one reader or a hundred. And two properties of the operating system make serving it almost free.

**The page cache.** An operating system keeps recently used file contents in spare memory. In a log, the newest records were written seconds ago, **and most consumers are reading the newest records.** So their reads are served from RAM and never touch the disk at all.

**Zero-copy.** Normally, sending a file over the network means copying it from the kernel into the program, and then from the program back into the kernel to send it. But the broker does not need to look at the bytes: **it stores them in the same format that consumers want.** So it asks the kernel to send them directly, with a system call named `sendfile`.

```
ordinary:   disk ─▶ page cache ─▶ broker memory ─▶ socket buffer ─▶ network
                                  (two extra copies, CPU busy)

zero-copy:  disk ─▶ page cache ────────────────────────────────▶ network
                                  (the broker never touches the bytes)
```

Even compression is preserved: **the batch the producer compressed is stored compressed, sent compressed and decompressed by the consumer.** The broker does almost no work per byte.

### When reads stop being cheap

One operational trap follows directly. **A consumer that is far behind is not reading from the page cache.** A new group replaying six days of history pulls old segments from disk, and in doing so **evicts the recent data that all the other consumers were reading from memory.** One backfill can slow down every live consumer on the broker.

It is a good detail to mention, along with the usual responses: throttle backfills, or serve old data from elsewhere, which is step 7.

### Reading the diagram

A second consumer box has appeared: **consumer group B**, with its own *fetch* arrow from the same leader. Nothing else changed, **which is the point.** Write an offset under each group, stop group B for an hour and describe what happens to group A, to the producers and then to B when it returns.

### What an interviewer will push on

*"How does Kafka support many independent consumers of the same data?"* The broker doesn't track individual messages. Each consumer group stores an offset per partition, so readers are independent, can rewind and add no write cost. Reads of recent data come from the page cache and are sent with zero-copy, so extra consumers are cheap.

> **New words**
> - **Consumer group:** a set of consumers that share the work of reading a topic and share one set of offsets.
> - **Consumer lag:** how many records a group has not yet processed.
> - **Zero-copy:** sending file data to the network without copying it through the application's memory.

### Check yourself

**1. A partition's newest offset is 5,000 and a group's committed offset is 4,200. What is its lag?**
About 800 records.

**2. A bug caused a consumer to write wrong totals for the past day. How does a log help?**
The records are still there. After fixing the bug, the group's offset is moved back a day and the records are processed again.

## 3
### The disk that dies

Partition 0 of `orders` lives on broker 1. **Broker 1's disk fails.** Every order not yet read by every consumer is gone, and the warehouse will never hear about them.

So keep copies.

### A leader and two followers

Each partition is stored on **three brokers.** One is the **leader** and two are **followers.**

- **All writes go to the leader**, which appends them to its log
- **Followers fetch from the leader**, continuously, and append the same records at the same offsets. They do it with the same fetch request a consumer uses

```
broker 1  ★ leader    [ 0  1  2  3  4  5  6  7 ]
broker 2    follower  [ 0  1  2  3  4  5  6  7 ]
broker 3    follower  [ 0  1  2  3  4  5  6    ]   ← one behind, for a moment
```

The three brokers are in different racks or zones, so that one power failure does not take all of them.

### When is a record safe?

A producer sends order 8812. **At what moment may we tell it "got it"?**

- When the leader has it? **Then the leader's disk can fail a millisecond later, and we lied**
- When all three have it? Safe. **But if broker 3 is down for repair, we can never say it again, and writes stop**

The first is unsafe and the second is fragile. Kafka's answer is in between, and it is a nice piece of design.

### The in-sync set

The leader maintains a list of the replicas that are **currently keeping up**, called the **in-sync replicas**, or **ISR.**

> **A record is committed once every replica in the in-sync set has it.**

And the set changes:

- All three healthy: ISR is `{1, 2, 3}`. A record needs all three
- **Broker 3 stops fetching** for longer than a threshold, say 30 seconds: **it is removed.** ISR is `{1, 2}`, and records commit with two. **Writes continue**
- Broker 3 comes back and catches up: **it is added again**

So it waits for all the replicas that are healthy, and does not wait for ones that are not.

### There has to be a floor

Follow the rule to its end. Broker 2 also fails. **ISR is `{1}`.** "Every replica in the in-sync set has it" is now satisfied by the leader alone, **and we are back to one copy, while telling producers that their data is safe.**

So there is a second setting, a minimum:

```
replication.factor    = 3     keep three copies
min.insync.replicas   = 2     refuse writes if fewer than two are in sync
```

With the ISR at `{1}`, **the leader rejects writes with an error.** An honest "I can't take this right now" beats a false "it's safe".

### The producer chooses how much to wait

The last knob is on the producer's side, and it is a standard interview question:

| `acks` | The producer is answered when | Can lose an acknowledged record if | Latency |
|---:|---|---|---:|
| `0` | It has been sent. No reply awaited | Almost anything happens | Lowest |
| `1` | **The leader** has it | **The leader dies** before followers copy it | Low |
| **`all`** | **Every in-sync replica** has it | Every in-sync replica is lost | A few ms more |

For orders and payments: `acks=all` with `min.insync.replicas=2`. For click tracking, where losing a few events is fine, `acks=1` may be the right choice.

### Consumers must not see uncommitted records

One more rule completes this, and it is the second half of the step's summary. Suppose the leader has record 7, **not yet on any follower**, and a consumer reads it and sends the customer an email. Then the leader dies. A follower takes over, **and it has never had record 7.** An email has been sent about an order that does not exist.

So the leader tracks a line called the **high watermark**: the highest offset that all in-sync replicas have. **Consumers are served only up to that line.**

```
leader's log     [ 0  1  2  3  4  5  6  7  8 ]
                                    ▲     ▲
                                    │     └── written, not yet committed
                                    │         INVISIBLE to consumers
                              high watermark
                              consumers may read up to here
```

Records 7 and 8 become visible a few milliseconds later, when the followers have them. **Anything a consumer has ever seen is guaranteed to survive a leader failure.**

### Reading the diagram

Two new boxes: **follower** and **follower**, with *replicate* arrows from the leader, and the change marked **+ three replicas.** Follow order 8812 with `acks=all`: draw the moment it reaches the leader, the moment the producer is answered and the moment a consumer can see it. Then kill one follower and do it again.

### What an interviewer will push on

*"When does Kafka consider a message committed, and what does acks=all mean?"* When all in-sync replicas have it. The in-sync set shrinks when a follower falls behind, so writes continue, and min.insync.replicas sets a floor below which writes are refused. Consumers only read up to the high watermark, so they never see a record that could vanish on failover.

> **New words**
> - **In-sync replicas (ISR):** the replicas that are currently caught up with the leader.
> - **High watermark:** the highest offset replicated to all in-sync replicas, and the limit of what consumers can read.
> - **acks:** the producer setting for how many acknowledgements a write requires.

### Check yourself

**1. Replication factor is 3, min.insync.replicas is 2 and two brokers holding the partition are down. Can a producer with acks=all write?**
No. Only one replica is in sync, which is below the minimum, so the write is rejected.

**2. Why aren't consumers allowed to read a record that only the leader has?**
If the leader failed, the record could disappear, and the consumer would have acted on something that no longer exists.

## 4
### The leader is gone

Broker 1, leader of partition 0, loses power at 14:03:22. **Producers are getting errors, and consumers are getting nothing.** Somebody must become the leader, in seconds.

### Who decides

A separate component called the **controller** watches the brokers. It notices that broker 1 has stopped responding and **chooses a new leader for each partition that broker 1 was leading.**

There must be only one opinion about who leads, or two brokers would both accept writes. So the controller's own state is kept with **consensus**: in modern Kafka, a few controller nodes running Raft, in a mode called KRaft. Older versions used ZooKeeper for this.

The arrangement is worth noticing. **Consensus is used for the small, rare decision, who leads, and not for every record.** Records flow through simple leader-to-follower copying, which is much faster.

### Who is eligible

At 14:03:22, the state was:

```
broker 1  ★ leader    [ 0  1  2  3  4  5  6  7  8 ]   ✗ dead
broker 2    in sync   [ 0  1  2  3  4  5  6  7    ]   high watermark: 7
broker 3    LAGGING   [ 0  1  2  3               ]   fell out of the ISR
```

Both 2 and 3 are alive. **Which should lead?**

- **Broker 2** is in the in-sync set. By definition, **it has every committed record**, 0 to 7
- **Broker 3** is missing 4 to 7, **all of which were committed**, acknowledged to producers and read by consumers

So the rule: **elect only from the in-sync set.** Broker 2 becomes leader and nothing that was promised is lost. Failover takes a second or a few.

### What happens to record 8?

A good detail to check. Broker 1 had record 8, which had **not** reached broker 2. It is gone from the new leader's log. **Is that data loss?**

No, in the sense that matters. Record 8 was above the high watermark, so **no consumer ever saw it, and with `acks=all` its producer was never told that it succeeded.** The producer gets an error or a timeout **and retries against the new leader.**

This is the payoff of the rules from the previous step. They were chosen so that this election is safe.

### When broker 1 comes back

At 14:40 the power is restored. Broker 1 boots, believing that it leads partition 0 and that offset 8 is some order. **Meanwhile broker 2 has written its own, different record 8**, and hundreds after it.

Two things protect the log:

- **Every leadership change increments an epoch number.** Broker 1 says "epoch 5". The cluster is at epoch 6, so **its writes and its claims are refused.** It is a fencing token, from the locks lesson
- **It truncates.** Before rejoining as a follower, it asks the leader where epoch 5 ended, **deletes everything it has beyond that point**, its orphaned record 8, and fetches the real history

### The hard question

Now change one detail of the scenario, and it becomes a real dilemma. **Suppose broker 2 also dies.**

```
broker 1    ✗ dead
broker 2    ✗ dead
broker 3    alive, but LAGGING    [ 0  1  2  3 ]
```

Nobody in the in-sync set is alive. There are exactly two options.

| | **Wait** for broker 1 or 2 to return | **Elect broker 3 anyway** |
|---|---|---|
| Partition | **Offline.** No reads, no writes | **Back in seconds** |
| For how long | Minutes, hours or until a disk is recovered | |
| Records 4 to 7 | **Safe** | **Gone, permanently.** Including ones consumers already acted on |
| Kafka calls it | The default | **Unclean leader election** |

There is no third column. **This is consistency against availability, in its most concrete form**, and the callout names it: an unclean election trades data for availability.

### So it is a per-topic decision

And the right answer depends on what the records are.

- **A topic of payments.** **Wait.** Being down for an hour is bad. Silently losing four acknowledged payments is far worse, and may not even be discovered
- **A topic of mouse movements for a heatmap.** **Elect.** Nobody cares about four thousand lost movements. An hour of downtime that backs up producers is the larger harm

It is a setting, `unclean.leader.election.enable`, per topic. In an interview, **giving both answers with an example of each is much stronger than picking one.**

### Many partitions at once

A last practical point. Broker 1 did not lead one partition. **It led 2,000**, and all of them need new leaders at 14:03:22. That is why leadership is spread evenly across brokers, so no single failure is too large, and why the controller's speed at processing thousands of elections matters. It was one of the main motivations for replacing ZooKeeper.

### Reading the diagram

A new box: **controller, consensus**, with an arrow labelled *elect.* Cross out the leader and narrate: who notices, who is chosen and why not the other one. Then cross out a second box so that only a lagging follower remains, and say what you would do for payments.

### What an interviewer will push on

*"A partition leader fails. How is a new one chosen, and can data be lost?"* The controller promotes a replica from the in-sync set, which has every committed record, and an epoch number fences the old leader. Data is lost only if you allow an unclean election from an out-of-sync replica when no in-sync one survives, which is a per-topic availability choice.

> **New words**
> - **Controller:** the component that tracks broker health and assigns partition leaders.
> - **Leader epoch:** a number incremented on each change of leader, used to reject a previous leader.
> - **Unclean leader election:** promoting a replica that is not in sync, accepting the loss of records it lacks.

### Check yourself

**1. Replicas A and B are in sync and C is far behind. The leader, A, fails. Who should lead?**
B. It has every committed record.

**2. For which topic would you enable unclean leader election: bank transfers or page-view counters?**
Page-view counters. Losing some is acceptable and staying available matters more. For bank transfers, waiting is safer.

## 5
### "Did that go through?"

A producer sends *"charge ₹500 to order 8812."* It waits for the acknowledgement. **Nothing comes back for 30 seconds.**

There are two possible histories, and from where the producer stands they are identical:

```
history 1                          history 2

producer ──record──▶  ✗ lost       producer ──record──▶  leader
                                                         appended, offset 912
                                                         replicated ✓
producer ◀── (nothing)             producer ◀──  ack  ✗ lost

the record DOES NOT exist          the record DOES exist
```

**If the producer does not retry, history 1 loses a charge. If it does retry, history 2 charges twice.** This is the same problem as a payment API timing out, and it is unavoidable over a network.

### So retry, and make retries recognisable

The producer must retry. The fix is to let the leader **tell that it has seen this record before.**

- When a producer starts, it is given a **producer id**
- It numbers the records it sends to each partition: **0, 1, 2, 3…**, a **sequence number**
- The leader remembers **the last sequence number it accepted from each producer**

```python
def append(partition, producer_id, seq, record):
    last = partition.last_seq.get(producer_id, -1)

    if seq <= last:
        return Ack(duplicate=True)          # seen it. don't write it again
    if seq > last + 1:
        raise OutOfSequence(expected=last + 1)

    partition.log.append(record)
    partition.last_seq[producer_id] = seq
    return Ack()
```

Replay history 2. The producer retries with **producer 77, sequence 41.** The leader looks up 77, sees that it has already accepted 41 and **answers "ok" without appending anything.** One charge record exists.

This is the **idempotent producer**, and in Kafka it is one setting that is on by default. Note the third branch too: a gap means that something earlier is missing, so it is refused, **which also preserves ordering when retries are in flight.** And the `last_seq` state is replicated with the log, so it survives a leader change.

### The other end has the same problem

The log now holds one copy. Turn to the consumer. It does two things for each record: **process it, and save its new offset.** A crash can happen between them, and the order you choose decides what kind of bug you get.

**Option A: save the offset first, then process.**

```
save offset 913
    ── crash ──
charge the card          ✗ never happens
```

On restart, the consumer resumes at 913. **Record 912 is skipped for ever.** This is **at-most-once.**

**Option B: process first, then save the offset.**

```
charge the card          ✓ done
    ── crash ──
save offset 913          ✗ never happens
```

On restart, the saved offset is still 912. **The record is processed again. The card is charged twice.** This is **at-least-once.**

### Choose B, and make processing idempotent

For almost everything, **at-least-once is the right choice**, because a duplicate can be handled and a silently skipped record usually cannot. So the consumer is written to tolerate seeing a record twice:

```python
def handle(record):
    with db.transaction() as tx:
        first_time = tx.execute(
            "INSERT INTO processed (event_id) VALUES (%s) "
            "ON CONFLICT DO NOTHING", record.id)
        if not first_time:
            return                       # done this one before
        tx.execute("INSERT INTO ledger ...")   # same transaction
```

The note that it has been processed and the effect of processing it **commit together.** A second delivery finds the note and does nothing.

### So is exactly-once possible?

This question is nearly guaranteed, and the precise answer is valuable.

| Scope | Exactly-once? |
|---|---|
| Producer to log | **Yes**, with producer id and sequence numbers |
| **Read from the log, compute, write to the same log** | **Yes**, with Kafka transactions, which commit the output records and the input offset atomically |
| Read from the log, write to **your database** | **In effect**, if the database write is idempotent or stores the offset in the same transaction |
| Read from the log, **send an email** | **No.** The mail server is not part of any of this. Use an idempotency key if it offers one, and accept rare duplicates |

The summary to say aloud:

> **Delivery is at-least-once. Exactly-once is a property of the effect, and you get it with idempotency or a shared transaction. It stops at the boundary of systems that don't take part.**

### Reading the diagram

No new boxes: both fixes live in the arrows that already exist. Put *producer 77, seq 41* on the arrow into the leader and lose the reply. Then put a crash on the arrow out to consumer group A, between processing and committing. **One of the two duplicates is stopped by the broker and one by the consumer.** Say which is which.

### What an interviewer will push on

*"Does Kafka give you exactly-once delivery?"* Within Kafka, yes for effects: idempotent producers deduplicate retries using a producer id and sequence number, and transactions commit outputs and offsets atomically. A consumer acting on an external system gets at-least-once, so I commit offsets after processing and make the processing idempotent.

> **New words**
> - **Idempotent producer:** a producer whose retried sends are detected and dropped by the broker.
> - **At-most-once / at-least-once:** processing each record zero or one times / one or more times.

### Check yourself

**1. A broker last accepted sequence 58 from producer 3. A record arrives from producer 3 with sequence 58. What does the broker do?**
It acknowledges it without appending it, because it is a retry of a record already stored.

**2. A consumer commits its offset before processing and then crashes. What happens to the record?**
It is never processed. On restart, the consumer begins after it.

## 6
### One file is not enough

So far we have reasoned about one partition: one file, one leader, on one broker. **A broker can take perhaps 100 MB/s of writes.** The `clicks` topic receives 2 GB/s.

### Split the topic

That is what partitions are for. `clicks` is divided into **32 partitions**, each a complete, independent log with its own leader, **spread over different brokers.**

```
topic: clicks

partition 0   leader on broker 1   ──▶  consumer a
partition 1   leader on broker 2   ──▶  consumer b
partition 2   leader on broker 3   ──▶  consumer c
...
partition 31  leader on broker 8   ──▶  consumer …
```

Writes are spread over many machines, and so are reads.

### Partitions cap your parallelism

Within a consumer group, **each partition is read by exactly one consumer at a time.** That is what preserves order. It also means:

| Partitions | Consumers in the group | What happens |
|---:|---:|---|
| 32 | 8 | Each consumer reads 4 partitions |
| 32 | 32 | One each. **Maximum parallelism** |
| 32 | 50 | **18 consumers sit idle.** There is nothing to give them |

So **the partition count is the ceiling on how many consumers can work at once.** If each consumer processes 5,000 records a second and you need 200,000, you need at least 40 partitions, whatever hardware you buy.

That makes partition count a capacity decision made in advance:

```
needed throughput        200,000 records/s
one consumer can do        5,000 records/s
consumers needed              40
partitions, with headroom     64
```

More partitions are not free, since each is open files, replication traffic and election work. And **increasing the count later changes which partition each key maps to**, which is disruptive. So it is sized with some room.

### Choosing the partition: the key

When a producer sends a record, which partition does it go to? **The record has a key, and the key is hashed.**

```python
partition = hash(key) % num_partitions
```

The same key always lands in the same partition, **so all records with that key stay in order.** This is the most important decision when designing a topic. Ask: *what must be processed in order?*

- For bank transactions, key by **account id.** A deposit must be seen before the withdrawal that spends it. Different accounts have no ordering between them, and can proceed in parallel
- For a chat app, key by **conversation id**
- For order updates, key by **order id**: *placed, paid, shipped* in that order

With no ordering requirement, leave the key empty and records are spread evenly.

### The hot key

Then reality. The `clicks` topic is keyed by **advertiser id**, which was sensible, until **one advertiser runs a campaign during the cricket final and is 40% of all clicks.**

```
partition 0   ███                        3%
partition 1   ███                        3%
partition 2   ██                         2%
partition 3   ████████████████████████  40%   ◀── one advertiser
partition 4   ███                        3%
```

**All of that advertiser's clicks hash to partition 3.** One broker is saturated, one consumer is hours behind and the other thirty-one are bored. **Adding partitions does not help at all**, because one key still hashes to one place.

### Salting

The standard fix is to deliberately split the hot key, by appending a small random number to it:

```python
SALTS = 8

def key_for(click):
    if click.advertiser in hot_keys:
        return f"{click.advertiser}:{random.randrange(SALTS)}"
    return click.advertiser
```

`acme` becomes `acme:0` through `acme:7`, **which hash to different partitions.** The 40% is now eight streams of 5%.

And there is a price, which is the second half of the step's summary. **Acme's clicks are no longer in order**, since they are in eight independent logs. Whether that matters depends entirely on the job:

- **Counting clicks per minute?** Order is irrelevant. Count in eight places and add the results. **Salt freely**
- **Processing a bank account's transactions?** Order is the whole point. **Salting is not available.** You would look for a finer natural key, or make that consumer faster

### Rebalancing

One more thing to know exists. When a consumer joins or leaves a group, **partitions are reassigned among the members**, and consumption of the moving partitions pauses. A group whose members crash and restart repeatedly can spend more time rebalancing than working. Cooperative rebalancing, which moves only what must move, and stable member ids are the usual mitigations.

### Reading the diagram

The diagram shows one partition leader. **Imagine it stacked 32 deep.** A new box has also appeared, *object storage*, which belongs to the next step. Send three clicks through the stack: one for a small advertiser, one for Acme before salting and one for Acme after. Which partition does each land in?

### What an interviewer will push on

*"How do you scale a topic, and what do you do about a hot key?"* Partition it, keyed by whatever needs ordering. Partition count caps consumer parallelism in a group, so size it from required throughput. A hot key pins to one partition regardless of count, so salt it if the processing doesn't need per-key ordering, and say what that gives up.

> **New words**
> - **Partition key:** the value hashed to choose a record's partition.
> - **Salting:** appending a random suffix to a hot key so its records spread over several partitions.
> - **Rebalance:** reassigning partitions among the consumers in a group.

### Check yourself

**1. A topic has 12 partitions and a consumer group has 20 members. How many members are doing work?**
12. The other 8 are idle.

**2. You salt a hot account key in a topic of bank transactions. What breaks?**
Ordering for that account. Its transactions spread over several partitions and may be processed out of order.

## 7
### How long do you keep it?

The product team asks for **seven days** of history, so that any consumer can replay a week. The analytics team asks for **thirty.**

Do the arithmetic before saying yes. It is the calculation that sizes the whole cluster.

### The arithmetic

```
incoming                         500 MB/s
per day        500 MB × 86,400   43 TB
replicated 3×                    130 TB per day

 7 days of retention             ~900 TB
30 days of retention             ~3.9 PB
```

If each broker comfortably holds 10 TB of disk:

```
brokers needed for  7 days        90
brokers needed for 30 days       390
```

And now the revealing comparison. **How many brokers does the traffic need?** At 100 MB/s of writes each, with replication, **about 15.**

> **You would be running 390 machines to do the work of 15, because you bought CPUs and memory in order to get disks.** And almost all of that data is read approximately never.

### The second problem with big brokers

Storage on the brokers hurts in another way, which is felt at 3 am. **A broker dies and must be replaced.** The new one has to copy everything the old one held:

```
10 TB at 200 MB/s  =  about 14 hours
```

For fourteen hours, those partitions have **two copies in place of three**, and the replacement is consuming network and disk that live traffic wants. **The more data a broker holds, the longer every failure lasts.**

### Notice the access pattern

Look at what is actually read:

```
age of data being read, share of all reads

  last few minutes   ████████████████████████████  95%
  last hour          █                             4%
  older                                            1%
```

Consumers that are keeping up read what was written seconds ago. **The other six days and twenty-three hours exist for replays and new consumers.** Hot and cold data are wildly different, and we are storing both on the most expensive tier.

### Tiered storage

So split them. **Recent data stays on the brokers. Older data is moved to object storage**, such as S3.

It is unusually easy to do, because of a decision from step 1: the log is already cut into **segment files that never change once closed.** An immutable file is the ideal thing to move.

```
partition 0

  object storage          [ seg 0 ][ seg 1 ][ seg 2 ] … [ seg 812 ]   30 days
  broker disk             [ seg 813 ][ seg 814 ][ seg 815 ▸ ]          6 hours
                                                          └ being written
```

```python
for seg in partition.closed_segments():
    if not seg.uploaded:
        object_store.put(seg.path, seg.file)
        metadata.mark_uploaded(seg)              # record it first
    if seg.uploaded and seg.age > LOCAL_RETENTION:
        seg.delete_local()                       # only then free the disk
```

A consumer asking for a recent offset is served as before, from memory. **A consumer asking for offset 4 million, from three weeks ago, is served by the broker fetching that segment from object storage.** It does not need to know.

### Run the numbers again

With six hours on brokers and thirty days in object storage:

| | All on brokers | **Tiered** |
|---|---:|---:|
| Data on broker disks | 3.9 PB | **~33 TB** |
| Brokers | 390 | **~15, sized by traffic** |
| Older data | On expensive disks, 3 copies | **Object storage, which does its own durability: store it once** |
| Replacing a failed broker | ~14 hours | **Well under an hour** |
| Extending retention to 90 days | Buy 800 more brokers | **Change a number. Pay for more storage** |

The last row is the strategic one. **Compute and storage now scale separately.**

And the costs, to be fair: reading old data is slower, tens to hundreds of milliseconds to begin, which is irrelevant for a replay, and there is one more system in the path for those reads. A welcome side effect is that **a large backfill no longer evicts the page cache that live consumers depend on**, the trap from step 2.

### Another kind of retention

One variant deserves a sentence, because it comes up. For a topic such as *current address of each user*, you do not care about history at all, only **the latest value per key.** Kafka's **log compaction** keeps the newest record for each key and discards older ones, so the log stays roughly the size of the data, and a new consumer can rebuild the current state by reading it.

### The whole answer, in one minute

> "A topic is split into partitions by key, each an append-only segmented log with a leader and two followers. Producers batch and compress, and consumers track their own offsets and read from the page cache. A record commits when all in-sync replicas have it, with a minimum of two, and leaders are elected only from that set. Retried sends are deduplicated by producer id and sequence number, and consumers are idempotent. Partition count caps parallelism. Closed segments are tiered to object storage, so brokers are sized by throughput and retention is a storage cost."

### Reading the diagram

The complete system, with the last box explained: **object storage**, on an arrow from the leader labelled *old segments.* Read two offsets through it: one written four seconds ago and one written three weeks ago. Then replace the leader's machine, and say what does **not** have to be copied.

### What an interviewer will push on

*"The business wants 30 days of retention. How does that affect the design?"* Do the multiplication: throughput times retention times replication gives petabytes, which would size the cluster by disk and make broker replacement take hours. Tier closed segments to object storage, keep hours locally and size brokers for traffic.

> **New words**
> - **Retention:** how long records are kept before being deleted.
> - **Tiered storage:** keeping recent data on local disks and older data in cheaper remote storage.
> - **Log compaction:** retaining only the most recent record for each key.

### Check yourself

**1. A cluster takes in 100 MB/s. How much disk do 10 days of retention with 3 replicas need?**
About 260 TB: 100 MB/s is 8.6 TB a day, times 10 days, times 3.

**2. Why are closed segments particularly easy to move to object storage?**
They never change again, so they can be copied once as ordinary immutable files.

**3. How does tiered storage make replacing a failed broker faster?**
The new broker only has to copy the few hours of data kept locally. Older data is already in object storage.
