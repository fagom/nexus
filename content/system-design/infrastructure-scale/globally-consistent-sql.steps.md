## 1
### Having both

For most of the previous lessons, scaling a database meant giving something up. Shard it, and you lose joins and transactions across shards. Replicate it across the world, and you accept stale reads.

This lesson is about a system that declines the trade. Google published a paper in 2012 describing **Spanner**: a database that is **sharded over thousands of machines, replicated across continents and still gives you ordinary SQL transactions with strong consistency.** CockroachDB and YugabyteDB are open systems built on the same ideas.

It is worth understanding how, and worth understanding **what it costs**, since the answer is not "nothing".

### The problem to keep in mind

One running example for the whole lesson. A payments company has accounts for customers around the world.

- **Alice's** account row is stored in one place
- **Bala's** account row is stored in another
- Alice sends Bala ₹5,000

```sql
BEGIN;
UPDATE accounts SET balance = balance - 5000 WHERE id = 'alice';
UPDATE accounts SET balance = balance + 5000 WHERE id = 'bala';
COMMIT;
```

On one Postgres server this is trivial. We want exactly these four lines to keep working when **Alice's row and Bala's row are on different machines in different cities**, when any machine can fail and when a data centre can burn down.

Specifically, we want:

1. **Atomicity.** Both updates happen or neither does
2. **Durability through disasters.** Once committed, it survives the loss of a data centre
3. **Strong consistency.** Once Alice is told it succeeded, **anyone, anywhere, who reads afterwards sees it**
4. **Scale.** Adding machines adds capacity

### The building blocks

Each requirement will be met by a different mechanism, and it helps to see the list before the details:

| Problem | Mechanism | Step |
|---|---|---|
| Too much data for one machine | **Split rows into ranges** | 1 |
| A machine or data centre fails | **Consensus replication**, per range | 2 |
| Which of two transactions came first? | **TrueTime** and commit wait | 3, 4 |
| A transaction touches two ranges | **Two-phase commit**, on top of consensus | 5 |
| Reads should be fast and not block writes | **Snapshot reads** at a timestamp | 6 |
| Latency of all of the above | **Data placement** | 7 |
| The network splits | **Majorities** | 8 |

It is a layered answer, and in an interview, laying it out in this order is most of the battle.

### The first block: ranges

A table is conceptually one long list of rows, sorted by primary key. **Cut it into contiguous pieces.**

```
accounts, sorted by id

  range A   [ aaron  … farid  ]   ──▶  alice is here
  range B   [ fatima … meera  ]   ──▶  bala is here
  range C   [ mohan  … zoya   ]
```

Each **range**, which Spanner calls a split, is the unit of almost everything: it is stored together, replicated together and moved between machines together. A range that grows too large or too busy is cut in two, automatically. A routing layer knows which range holds which keys.

### Now look at Alice's transfer

With the data cut up, the four lines of SQL mean something more interesting. **Alice is in range A and Bala is in range B.** So the transaction involves two ranges, on two different sets of machines.

One of the two will run the show, the **coordinator**, and the other is a **participant.** They must agree to commit together.

### Ranges or hashing?

A short aside that interviewers like. The key-value store lesson placed keys by hash, and this places them by range. The difference is what queries you want:

- **Hashing** spreads load evenly and **destroys ordering.** `WHERE created_at BETWEEN` must ask every shard
- **Ranges** keep neighbouring keys together, so **scans and related rows are local**, at the risk of hot spots if everyone writes to the same end

A SQL database wants the second.

### Reading the diagram

Three boxes: an **application**, a **coordinator leader for range A** and a **participant leader for range B**, with an arrow between the last two labelled *prepare · commit.* That is Alice and Bala. Every later step adds one thing to this picture, and by step 6 you should be able to say why each is there.

### What an interviewer will push on

*"How can a database be globally distributed and still support ACID transactions?"* Lay out the layers: rows split into ranges, each range replicated with consensus, transactions across ranges using two-phase commit between range leaders and timestamps from clocks with bounded uncertainty to order everything. Then say the price is write latency.

> **New words**
> - **Range (split):** a contiguous span of rows, by primary key, that is stored and replicated as a unit.
> - **Strong consistency:** once a write is acknowledged, all subsequent reads anywhere see it.

### Check yourself

**1. Why does a transfer between two accounts potentially need coordination between machines?**
The two rows may be in different ranges, which are stored and led by different machines.

**2. Why would a SQL database partition by key range and not by hash?**
Range partitioning keeps adjacent keys together, so range scans and related rows can be served from one place.

## 2
### The machine with Alice's money on it

Range A lives on a machine in Mumbai. It catches fire.

If that machine held the only copy, Alice's balance is gone. If there was a second copy updated asynchronously, **the last few seconds of transactions are gone**, which for a payments company is not much better. We promised that a committed transaction survives.

### Replicate each range with consensus

So every range is stored **several times, in different places, and the copies are kept identical by a consensus protocol.** Spanner uses Paxos. CockroachDB uses Raft, which you have met in the consensus lesson. For understanding this design they are interchangeable.

```
range A
  replica 1   Mumbai      ★ leader
  replica 2   Hyderabad
  replica 3   Delhi
```

The three form a **group.** One is elected **leader**, and all writes to the range go through it.

### One write, step by step

Alice's balance changes from ₹20,000 to ₹15,000.

```
1. the change reaches the leader in Mumbai
2. Mumbai appends it to its log
3. Mumbai sends it to Hyderabad and Delhi, in parallel
4. Hyderabad stores it on disk and replies   ── 2 of 3 have it
5. MAJORITY REACHED. the write is committed
6. Mumbai answers the client
7. Delhi's reply arrives a little later. fine
```

The rule is in step 5. **A write is committed once a majority of the group has it durably.** Not all. Not one. A majority.

### Walk through the fires

That rule is what gives the guarantee, so test it.

- **Delhi burns down.** Mumbai and Hyderabad are still a majority. **Writes continue. Nobody notices**
- **Mumbai, the leader, burns down.** Hyderabad and Delhi are a majority. Within seconds **they elect a new leader**, and because every committed write reached a majority, **at least one of the two has every committed write.** The protocol ensures that the one elected is up to date. Writes resume
- **Mumbai and Hyderabad both go.** Delhi alone is one of three. **It refuses to accept writes.** That is correct: it cannot know whether the others are dead or merely unreachable and carrying on without it

So the sentence in the step: **losing a minority of replicas changes nothing for clients.**

### How many copies?

| Replicas | Majority | Can lose | Typical use |
|---:|---:|---:|---|
| 3 | 2 | 1 | Three zones in one region |
| **5** | **3** | **2** | **Survive a region loss plus another failure** |
| 7 | 4 | 3 | Rare. Slower writes |

Odd numbers, because a fourth replica raises the majority to 3 and still only tolerates one failure.

### One group per range, not one for the database

This is the detail that makes it scale. **Every range has its own independent group, with its own leader and its own log.**

```
              Mumbai    Hyderabad   Delhi
range A        ★ lead     copy       copy
range B        copy       ★ lead     copy
range C        copy       copy       ★ lead
```

A million ranges means a million small consensus groups running side by side. **Leaders are spread around, so write load is spread around.** A machine typically leads some ranges and follows in thousands of others. If all data went through one group, its leader would be the throughput limit of the entire database.

### What it costs

Every write now waits for **a network round trip from the leader to the nearest majority.** That is the price of durability, and it depends entirely on geography:

| Replicas placed in | Added to every commit |
|---|---:|
| Three zones of one city | ~2 ms |
| Three cities in India | ~20–30 ms |
| **Three continents** | **~100–150 ms** |

Hold on to that table. **The speed of light is a line item in this database's write latency**, and step 7 is largely about spending it well.

### The leader has a lease

One mechanism to mention because reads will depend on it. A newly elected leader is granted a **lease**: a period, say ten seconds, during which the others promise not to elect anyone else. **While its lease is valid, a leader knows it is the leader**, and can answer reads of the newest data by itself, without asking the group.

### Reading the diagram

Two new boxes: **replicas A** and **replicas B**, each with an arrow labelled *consensus.* There are now two independent groups in the picture. Set fire to one replica of A and ask what Alice's transfer does. Then set fire to two.

### What an interviewer will push on

*"How does the database survive a data centre failure without losing committed transactions?"* Each range is replicated across failure domains with Raft or Paxos, and a write is acknowledged only after a majority has persisted it. Losing a minority changes nothing, and any new leader has all committed writes. State the cost: a majority round trip per commit.

> **New words**
> - **Consensus group:** a set of replicas that agree on a single ordered log of changes using a protocol such as Raft or Paxos.
> - **Majority commit:** treating a write as committed once more than half the replicas have stored it.
> - **Leader lease:** a time-bounded guarantee that no other replica will become leader.

### Check yourself

**1. A range has 5 replicas. How many can fail before writes stop?**
Two.

**2. Why give each range its own consensus group?**
So that different ranges can commit in parallel under different leaders. A single group would limit the whole database to one leader's throughput.

## 3
### A problem that looks too silly to be hard

We can commit transactions durably. Now a question that sounds like it should need no discussion: **which of two transactions happened first?**

### Why we need to know

The bank closes its books at midnight. A report asks: *what was the total balance of all accounts at 00:00:00?* To answer, the database stamps every transaction with a time, and includes exactly those stamped before midnight.

Now this happens:

1. **T1**: Alice deposits ₹5,000. It commits, on a machine in Mumbai. She sees "Done"
2. She rings Bala: "it's there, go ahead"
3. **T2**: Bala, having heard her, moves that ₹5,000 onwards. It commits, on a machine in Singapore

**T1 definitely happened before T2.** A phone call happened between them. T2 could not have occurred without T1.

### Ask the clocks

Each machine stamps its transaction with its own clock. And machine clocks are wrong, by a little. The Mumbai machine's clock is **running 40 ms fast.**

```
real time      what happens               timestamp it gets

00:00:00.000   T1 commits in Mumbai       00:00:00.040   (clock is +40 ms)
00:00:00.015   T2 commits in Singapore    00:00:00.015   (clock is right)
```

Read the right-hand column. **T2, which happened second, has the earlier timestamp.**

Now run a report "as of 00:00:00.020". **It includes T2 and excludes T1.** It shows ₹5,000 leaving an account that it had not yet arrived in. The money has been spent before it existed.

No bug in any code. No failed machine. Two clocks disagreed by less than a twentieth of a second.

### How wrong are clocks?

It is worth having a feel for it:

- A computer's quartz oscillator drifts, commonly by **tens of milliseconds an hour**
- NTP corrects it against time servers, typically to within **a few milliseconds**, and **sometimes much worse**: hundreds of milliseconds under network trouble
- A virtual machine that is paused and resumed can be **seconds** off
- **And the machine does not know that it is wrong.** It asks its clock and receives a confident number

### The obvious fixes

| Idea | Problem |
|---|---|
| "Sync the clocks better" | Reduces the error. **Never makes it zero**, and the bug needs only an error larger than the gap between two transactions |
| "Use one central server to hand out timestamps" | **Correct.** Every transaction on earth now makes a round trip to it, from Singapore to wherever it is, and it is a bottleneck. Some systems accept this within one region |
| "Use logical clocks, Lamport timestamps" | Orders events that **communicate through the database.** Alice told Bala **over the phone.** No message passed between the machines, so no logical clock can see the dependency |
| "Use vector clocks" | Same blindness to the phone call, and they grow |

### Name the property

What we want has a name: **external consistency**, which is essentially linearizability for transactions.

> **If T1 finishes committing before T2 begins, in the real world, then T1's timestamp is smaller than T2's.**

Note "in the real world". The phone call counts. A user who saw a confirmation and then clicked something else counts. It is the guarantee that makes a distributed database behave like a single machine from the outside.

### The shift in thinking

Look at the failure once more. The trouble is not that the Mumbai clock was 40 ms fast. **The trouble is that it did not know it might be.** It said ".040" as if that were a fact.

Suppose a clock could answer differently:

> *"The time is somewhere between .000 and .050. I can't tell you where in that range. **I can promise it is in that range.**"*

That is a much humbler answer, and it turns out to be enough to solve the problem completely. How is the next step, and it is one of the more beautiful ideas in systems.

### Reading the diagram

No new boxes. Put a clock face on the coordinator for range A that reads 40 ms fast, and a correct one on range B. Run T1 on A, make a phone call and run T2 on B. Write the two timestamps down yourself and see the inversion happen.

### What an interviewer will push on

*"Why can't you just order transactions by the timestamp of the server that committed them?"* Clocks on different machines disagree. If one is ahead, a transaction that finished first can get a later timestamp than one that started after it, so snapshot reads can see effects without their causes. Give the two-machine example.

> **New words**
> - **Clock skew:** the difference between what two machines' clocks report at the same moment.
> - **External consistency:** the guarantee that if one transaction commits before another begins in real time, it receives the earlier timestamp.

### Check yourself

**1. Machine A's clock is 30 ms fast. T1 commits on A, and 10 ms later T2 commits on B, whose clock is correct. Which has the smaller timestamp?**
T2, by 20 ms, even though T1 happened first.

**2. Why don't Lamport clocks solve the phone call example?**
They capture ordering only through messages between participating machines. The dependency passed outside the system.

## 4
### A clock that admits it

Google's answer is an API called **TrueTime.** It has one interesting method. Ask it the time and it returns **an interval**:

```python
TT.now()
# Interval(earliest=10:42:07.996, latest=10:42:08.004)
```

The contract: **the true time is definitely somewhere between those two values.** The width reflects how uncertain the machine currently is. Google keeps it small, typically **a few milliseconds**, with GPS receivers and atomic clocks in its data centres.

### The rule that uses it

When a transaction is ready to commit, the leader does two things:

1. **Pick the timestamp**: take `s = TT.now().latest`, the top of the interval
2. **Wait**: do not make the transaction visible, or tell anyone it succeeded, **until `TT.now().earliest > s`**

```python
def commit(txn):
    s = TT.now().latest                 # 1. choose
    txn.timestamp = s
    replicate(txn)                      #    consensus, meanwhile

    while TT.now().earliest <= s:       # 2. commit wait
        sleep(0.001)

    make_visible(txn)
    reply_ok(txn)
```

That is the whole idea. **Pick a time that might be in the future, and then wait until it is certainly in the past.** It is called **commit wait.**

### Watch it on a clock

T1 commits. TrueTime's uncertainty is ±4 ms.

```
real time   TT.now()           what T1 is doing

  .100      [ .096 , .104 ]    picks s = .104
  .103      [ .099 , .107 ]    earliest .099 ≤ .104. wait
  .106      [ .102 , .110 ]    earliest .102 ≤ .104. wait
  .109      [ .105 , .113 ]    earliest .105 > .104. DONE
                               visible. "Done" sent to Alice
```

Look at the last line. When Alice is told *Done*, **it is certain that the real time is past .104**, whatever anybody's clock says.

### Now the phone call

Alice hears *Done* at .109. She rings Bala. His transaction T2 begins some time after that.

T2 picks its timestamp as `TT.now().latest`. **The true time is already past .104, and `latest` is by definition not earlier than the true time.** So T2's timestamp is greater than .104.

> **T2's timestamp > T1's timestamp. Guaranteed.**

On any machine, in any country, however wrong its clock is, **provided the interval it reports contains the true time.** No messages were exchanged between the two machines. The ordering came from waiting.

It is worth pausing until that feels obvious. The argument is only three steps: *I waited until my timestamp was in the past. You started after I finished waiting. So your timestamp is later.*

### What the wait costs

The wait is roughly **twice the uncertainty.**

| Clock uncertainty | Commit wait | Verdict |
|---:|---:|---|
| ±1 ms | ~2 ms | **Unnoticeable** |
| ±4 ms | ~8 ms | Cheap |
| ±7 ms | ~14 ms | Fine |
| ±250 ms, ordinary NTP on a bad day | **~500 ms** | **Unusable** |

Now the hardware makes sense. **GPS antennas and atomic clocks are not what makes the system correct. They are what makes it fast.** Correctness comes from the interval being honest. Speed comes from the interval being narrow.

And the wait **overlaps with replication**, which is happening at the same time. If the consensus round trip takes 20 ms and the commit wait is 8, the wait is largely free.

### If the clocks get worse

The system degrades in the right direction. If a machine loses contact with its time sources, **its interval widens, so its commits wait longer.** It becomes slower and stays correct. And a machine whose clock is misbehaving beyond its stated bound is removed from service, because an interval that does not contain the true time is the one thing the argument cannot survive.

### Without atomic clocks

A likely follow-up: *"we don't have Google's hardware."* Good answers:

- **Cloud providers now offer tightly synchronised clocks** with error bounds, such as AWS's Time Sync Service
- **CockroachDB** uses ordinary clocks with a configured maximum offset and **hybrid logical clocks**, and handles the uncertainty differently: a read that sees a value inside the uncertainty window is restarted. It gives serialisable transactions, with somewhat weaker real-time guarantees
- **Some systems use a timestamp oracle**, the central server from step 3, and accept the round trip

### Reading the diagram

A new box: **TrueTime, [earliest, latest]**, with an arrow from the coordinator. The label is the API. Narrate Alice's commit: what the coordinator asks, what it does with the top of the interval and **what it refuses to do until the bottom has caught up.**

### What an interviewer will push on

*"How does Spanner order transactions globally without a central timestamp server?"* TrueTime returns a time interval guaranteed to contain the real time. A transaction takes the latest bound as its timestamp and waits until the earliest bound has passed it before becoming visible, so any transaction that starts afterwards must get a larger timestamp. The cost is a wait of about twice the clock uncertainty.

> **New words**
> - **TrueTime:** a clock API that returns an interval guaranteed to contain the actual time.
> - **Commit wait:** delaying the visibility of a transaction until its timestamp is certainly in the past.

### Check yourself

**1. TrueTime uncertainty is ±5 ms. Roughly how long is the commit wait?**
About 10 ms.

**2. A machine's clock uncertainty grows to ±100 ms. Does the database become incorrect?**
No, as long as the reported interval still contains the true time. Its commits become slower, since they must wait longer.

## 5
### Both, or neither

Now the transfer itself. **Alice is in range A, led from Mumbai. Bala is in range B, led from Singapore.** ₹5,000 must leave one and arrive in the other, and it must be impossible for only one of those to happen.

### Why two commits is not enough

The naive version commits A and then commits B.

```
commit A:  alice −5,000    ✓
           ── the network to Singapore drops ──
commit B:  bala  +5,000    ✗
```

**Five thousand rupees have ceased to exist.** Retrying helps until the retry also fails. Undoing A might fail too. We need both sides to agree *before* either makes anything final.

### Two-phase commit

The classic protocol, which you have met in the distributed transactions lesson. One range leader acts as **coordinator**, say A. The other is a **participant.**

**Phase 1: prepare.** *"Can you do your part? Don't do it yet. Just promise that you can."*

- B takes a lock on Bala's row, checks everything and **writes "I have prepared this transaction" durably**
- B replies: **yes**
- From now on, **B may not change its mind.** It will commit or abort as told

**Phase 2: commit.** *"Everyone said yes. It's happening."*

- The coordinator **writes the decision, COMMIT, durably**
- It tells B
- Both apply their changes and release their locks

```
  app          A (coordinator)         B (participant)
   │  commit        │                       │
   │───────────────▶│  prepare              │
   │                │──────────────────────▶│  lock bala
   │                │                       │  log "prepared"
   │                │◀──────────────────────│  yes
   │                │  log "COMMIT"         │
   │                │  commit wait          │
   │◀───────────────│  ok                   │
   │                │  commit               │
   │                │──────────────────────▶│  apply, unlock
```

If B had said **no**, or had not answered, the coordinator logs ABORT and nobody changes anything.

### The famous weakness, and its fix

Two-phase commit has a notorious problem. **Suppose the coordinator crashes after B has said yes and before B hears the decision.** B is stuck. It promised, so it cannot abort. It has not been told, so it cannot commit. **Bala's row is locked until a particular machine comes back**, which might be tomorrow.

This is why 2PC has a bad reputation. And it is exactly what step 2 fixes:

> **The coordinator is not a machine. It is a consensus group.**

"A logs COMMIT" means **the decision is replicated to a majority of range A's replicas.** If the machine in Mumbai dies a millisecond later, Hyderabad is elected leader of range A, **reads the decision from its log and finishes the job.** The same for B's "prepared".

So: two-phase commit provides atomicity *across* ranges, and consensus provides fault tolerance *within* each one. **No single crashed machine can block the outcome.** That composition is the heart of the design.

### Count the round trips

The callout says to do this aloud, and it is worth practising. Take Alice's transfer, with replicas of each range spread over nearby cities, about 20 ms to reach a majority, and 60 ms between Mumbai and Singapore.

| Step | Involves | Time |
|---|---|---:|
| Coordinator asks B to prepare | Mumbai → Singapore | 30 ms |
| B replicates "prepared" | **Majority round trip in B** | 20 ms |
| B replies yes | Singapore → Mumbai | 30 ms |
| Coordinator replicates "COMMIT" | **Majority round trip in A** | 20 ms |
| Commit wait | Overlaps the above | ~0 |
| **Alice hears "Done"** | | **~100 ms** |
| B is told to commit and unlocks | After the reply | off the critical path |

About a tenth of a second, and you can see where each part of it comes from. **Two consensus writes and one round trip between the two leaders.** If an interviewer then changes the scenario, "what if Bala's range is led from Virginia?", you can recompute it in front of them. That is the point of counting.

### And what if it touched one range?

If Alice and Bala happened to be **in the same range**, none of the coordination is needed. **One consensus write, about 20 ms, and done.** No prepare, no second leader.

That five-times difference is the most important performance fact about using such a database, and it leads directly to step 7: **arrange for the rows that change together to live together.**

### Locks are held while all this happens

One consequence to note. From prepare to commit, Alice's and Bala's rows are locked, for around 100 ms here. **So one row can take only about ten of these transfers a second.** A popular merchant account that receives payments from everyone is a hot row, and needs a different schema, such as splitting it into sub-accounts.

### Reading the diagram

The arrow that was there from the first step, *prepare · commit*, can now be read properly, together with the two *consensus* arrows below it. Put the 100 ms on the diagram: a number on each arrow. Then crash the coordinator machine after B says yes and narrate the recovery.

### What an interviewer will push on

*"Isn't two-phase commit blocking if the coordinator fails?"* Classic 2PC is. Here the coordinator and participants are each consensus groups, and the prepared and commit records are replicated, so if a leader machine dies another replica takes over with the same state and completes the protocol. Then offer the latency count.

> **New words**
> - **Two-phase commit (2PC):** a protocol in which all participants first promise they can commit and then all commit or abort together.
> - **Coordinator / participant:** the party that decides the outcome of a distributed transaction / a party that carries out part of it.

### Check yourself

**1. A participant has replied "yes" to prepare. May it abort on its own?**
No. It has promised to follow the coordinator's decision, whichever it is.

**2. A consensus round takes 30 ms and leaders are 50 ms apart one way. Roughly how long does a two-range commit take before the client hears success?**
About 160 ms: 50 to send prepare, 30 to replicate it, 50 for the reply and 30 to replicate the commit decision.

## 6
### Reading without getting in the way

Most traffic is reads. And one kind of read would be a disaster with what we have so far.

At midnight, finance runs: **"total of all balances."** It touches every range in the database and takes **four minutes.** If reads take locks, as writes do, then for four minutes **no transfer anywhere in the company can commit**, because every row it wants is locked by a report.

### Keep old versions

The answer is a technique called **multi-version concurrency control**, MVCC, which Postgres also uses. **An update does not overwrite a row. It adds a new version, labelled with the commit timestamp.**

```
alice.balance

   value     committed at
  ₹15,000    23:58:41.104     ← newest
  ₹20,000    21:15:07.552
  ₹18,500    14:02:33.018
```

Now "what was Alice's balance at time *t*?" has a mechanical answer: **the newest version with a timestamp ≤ t.**

```python
def read_at(row, t):
    for version in row.versions:           # newest first
        if version.ts <= t:
            return version.value
    return None
```

### So a read picks a time

A read-only transaction begins by **choosing a timestamp**, and then reads every row as of that instant. That is a **snapshot read.**

Run the midnight report as of `00:00:00`:

- It reads Alice as of midnight, Bala as of midnight and ten million others as of midnight
- At 00:01:30, while it is still running, **Alice sends Bala another ₹5,000.** That transfer commits normally, **with new versions stamped 00:01:30**
- The report reaches Bala's row at 00:02:10. **It sees his midnight version and ignores the newer one**

The report took four minutes, **took no locks, blocked nobody and produced a perfectly consistent picture of one instant.** Money in flight is not counted twice or missed.

### And TrueTime is why the picture is true

Notice what the report relies on: **that every transaction with a timestamp before midnight really did happen before midnight, and every one after really happened after.** That is the external consistency bought in step 4. Without it, a snapshot could include Bala's onward payment and miss Alice's deposit. **The commit wait on the write side is what makes lock-free reads safe on the read side.**

### Reading from next door

The second gift. Range A has replicas in Mumbai, Hyderabad and Delhi, and its leader is in Mumbai. An application server **in Delhi** wants to read Alice's balance as of 23:59.

Does it need to go to Mumbai? **No.** There is a replica in the same building. The only question is whether that replica knows everything that happened up to 23:59.

Each replica tracks a **safe time**: *"I am guaranteed to have all writes with timestamps up to here."*

```python
def snapshot_read(replica, key, t):
    if replica.safe_time < t:
        replica.wait_until(lambda: replica.safe_time >= t)
    return read_at(replica.rows[key], t)
```

- Safe time is 23:59:58 and we want 23:59:00: **answer immediately, locally, in a millisecond**
- Safe time is 23:58:50: **wait a moment** for the replica to catch up, or ask another

So **any sufficiently caught-up replica can serve a consistent read.** Reads scale with the number of replicas and are served from nearby.

### Three kinds of read

It is useful to have the menu, because the choice is made per query:

| Kind | Timestamp | Served by | Latency | For |
|---|---|---|---|---|
| **Read-write transaction** | Now, with locks | Leaders | Highest | "Check the balance, then debit it" |
| **Strong read-only** | Now, no locks | A replica, once it is caught up to now | Low to moderate | "Show me my balance" |
| **Bounded stale** | "Any time in the last 15 s" | **The nearest replica, at once** | **Lowest** | A product catalogue, a dashboard |

The third row is underused. **If fifteen seconds of staleness is acceptable, the database can pick a timestamp that the local replica already has, and never wait at all.** And the result is still internally consistent: it is a true picture of one moment, a slightly older one.

A classic mistake is in the first row. **If you read a value in order to decide on a write, the read must be inside the read-write transaction.** Reading a balance of ₹20,000 from a snapshot and then debiting ₹18,000 in a separate transaction is check-then-act again.

### The price of history

Old versions occupy space, so a background process removes versions older than a retention window, say an hour or a day. That window is also **how far back you can read**, which gives a pleasant operational feature: after a bad script deletes rows at 2:14, you can read the table as of 2:13.

### Reading the diagram

A new box: **nearby replica**, with an arrow straight from the application labelled *snapshot read.* Notice what that arrow does not touch: **the coordinator, the leaders and any locks.** Run the midnight report along it while Alice's transfer goes the long way round.

### What an interviewer will push on

*"How can read-only queries be consistent without taking locks?"* MVCC with globally meaningful commit timestamps. A read picks a timestamp and sees the newest version of each row at or before it, on any replica whose safe time has reached it. Mention bounded-staleness reads for serving from the nearest replica without waiting.

> **New words**
> - **MVCC:** multi-version concurrency control. Keeping several timestamped versions of each row so readers and writers do not block each other.
> - **Snapshot read:** a read of the database as it was at a single timestamp.
> - **Safe time:** the timestamp up to which a replica is guaranteed to have all committed writes.

### Check yourself

**1. A row has versions at t=10, t=25 and t=40. What does a snapshot read at t=30 return?**
The version from t=25.

**2. Why can a long report run without blocking payments in this design?**
It reads older, timestamped versions and takes no locks, while payments create new versions.

## 7
### The same query, 5 ms or 500

A team moves their app onto this database. Everything works. **And the checkout page takes 1.4 seconds.** Nothing is broken and no query is slow in the usual sense. This step is why, and it is the difference between knowing how the system works and knowing how to use it.

### Count the groups

Checkout creates an order with five line items:

```sql
BEGIN;
INSERT INTO orders      (id, customer_id, total) VALUES (...);
INSERT INTO order_items (order_id, sku, qty)     VALUES (...);  -- × 5
COMMIT;
```

Where do those six rows go? **With default placement, each table is split into ranges independently.** So the order might be in range 14, its items scattered over ranges 302, 87, 455 and two more.

This "simple insert" is now **a two-phase commit across six consensus groups, led from who knows where.** It waits for the slowest of them.

> **Every additional range a transaction touches adds a consensus round to wait for.** That sentence explains most performance problems with such databases.

### Fix 1: keep children with their parent

An order's items are almost always read and written together with the order. So **tell the database to store them together.** Spanner calls this **interleaving**:

```sql
CREATE TABLE orders (
  id          STRING(36) NOT NULL,
  customer_id STRING(36) NOT NULL,
  total       INT64
) PRIMARY KEY (id);

CREATE TABLE order_items (
  id   STRING(36) NOT NULL,        -- the order's id
  line INT64      NOT NULL,
  sku  STRING(64),
  qty  INT64
) PRIMARY KEY (id, line),
  INTERLEAVE IN PARENT orders ON DELETE CASCADE;
```

The child's primary key **begins with the parent's**, so in sort order the rows sit directly after it:

```
range 14
  orders       o_881
  order_items  o_881 / 1
  order_items  o_881 / 2
  order_items  o_881 / 3
  orders       o_882
  order_items  o_882 / 1
```

**Same range. One consensus group. No two-phase commit at all.** The same checkout goes from six groups to one. And reading an order with its items is one contiguous scan.

### Fix 2: put the leader near the writers

Every write goes to the range's leader and waits for a majority from there. Consider Indian customers, with a range **whose leader happens to be in Virginia**:

```
app in Mumbai  ──▶  leader in Virginia         200 ms round trip
                    leader ──▶ majority         60 ms
                                               ──────
                                               260 ms per commit
```

Move the leader, and a majority of replicas, to Indian regions:

```
app in Mumbai  ──▶  leader in Mumbai            2 ms
                    leader ──▶ majority in      20 ms
                    Hyderabad
                                               ──────
                                                22 ms per commit
```

**Twelve times faster, with no change to code.** Databases of this kind let you set placement policy per table or per row, so that *customers where country = 'IN'* are led from India and European ones from Frankfurt. It often serves data residency laws at the same time.

The trade is visible too: if all of a range's replicas are in one country, **it does not survive the loss of that country.** That is step 8.

### Fix 3: do not make every insert go to the same place

And then the trap in the callout, which catches nearly everyone once. Coming from Postgres, you write:

```sql
id BIGSERIAL PRIMARY KEY      -- 1, 2, 3, 4, ...
```

Remember that ranges are **ranges of the primary key.** If keys only ever increase, **every new row belongs at the very end, in the last range.**

```
range A   [ 1 … 4M ]        idle
range B   [ 4M … 8M ]       idle
range C   [ 8M … 12M ]      idle
range D   [ 12M … ∞ ]       ████████████  every insert in the company
```

You have a hundred machines and **one of them is doing all the writing.** Splitting range D does not help, because the next insert goes to the end of the new last piece.

The fix is a key that spreads: **a random UUID**, or a hash prefix, or a bit-reversed sequence. **A timestamp as the first column of a key has the same problem as a counter**, which catches event tables.

```sql
id UUID PRIMARY KEY DEFAULT gen_random_uuid()
```

### A checklist for a schema review

Compressed into what you would say in a design review:

1. **Which rows change together?** Make them share a key prefix
2. **Where are the writers?** Put the leaders there
3. **Are inserts spread over the key space?** No sequential or time-first primary keys
4. **Is there a row everybody updates?** A global counter will serialise on its lock. Split it
5. **How many ranges does the hottest transaction touch?** If the answer is more than one or two, look again

### Reading the diagram

The same boxes. Imagine Alice and Bala's rows in the same range, and **delete from the picture everything that is no longer needed.** A coordinator, a participant and two consensus groups become one leader and one group. That before and after is this step.

### What an interviewer will push on

*"Writes to your globally distributed SQL database are slow. What do you look at?"* How many ranges each transaction touches and where their leaders are. Co-locate rows that commit together with interleaving or shared key prefixes, place leaders near writers and check for a sequential primary key concentrating inserts on one range.

> **New words**
> - **Interleaving:** storing child rows physically with their parent row by giving them the parent's key as a prefix.
> - **Leader placement:** choosing which region hosts the leader for a range.
> - **Hot range:** a range receiving a disproportionate share of traffic.

### Check yourself

**1. A table's primary key is `created_at`. What problem do you expect under heavy inserts?**
All new rows sort to the end, so every insert goes to the last range and one leader handles all the writes.

**2. Why does interleaving order items under their order speed up checkout?**
The order and its items end up in the same range, so the transaction needs one consensus commit and no two-phase commit across ranges.

## 8
### The cable is cut

The last question is the one that every distributed database must eventually answer. **The network splits.** Some machines can talk to each other and not to the rest. What happens?

### Set the scene

Range A has five replicas:

```
  Mumbai   Hyderabad   Delhi        Singapore   Tokyo
     ●         ●         ●              ●         ●
```

An undersea cable is cut. **The three Indian replicas can reach each other. Singapore and Tokyo can reach each other. Neither side can reach the other.** Every machine is healthy. Applications exist on both sides.

### Each side reasons the same way

A replica may commit a write only with a **majority, 3 of 5.**

**In India**, three replicas. *"We are three. That is a majority."* They have a leader, or elect one, **and keep accepting writes.** Alice pays her landlord in Pune as if nothing had happened.

**In Singapore and Tokyo**, two replicas. *"We are two. That is not a majority."* **They refuse writes.** An application in Tokyo that tries to update a row in range A gets an error, or waits.

### Why refusing is the right answer

It feels harsh, since those machines work fine. So play out the alternative. Suppose both sides accepted writes, and Alice has ₹20,000.

- In India, she spends ₹18,000 on rent. Balance check: fine. **Committed**
- In Tokyo, at the same time, a scheduled payment of ₹15,000 runs. Balance check, against Tokyo's copy: fine. **Committed**
- The cable is repaired. **She has spent ₹33,000 of her ₹20,000**, and both transactions were confirmed to the people receiving the money

There is no way to merge that. **The majority rule exists to make this state unreachable**, and it works because two disjoint groups cannot both contain 3 of 5.

In CAP terms: **this is a CP system.** During a partition it keeps consistency and gives up availability on the minority side. The key-value store lesson made the opposite choice, deliberately, for shopping carts.

### What still works on the minority side

It is not a total outage there, and saying so is a good detail. **Tokyo can still serve snapshot reads of the past**, as of a timestamp before the cable was cut, from its own replica. A customer in Tokyo can look at last night's statement. They cannot make a payment from a range led in India.

And **ranges whose majority is on their side keep taking writes.** Placement is per range, so a range with three replicas in Japan and Singapore is fully available in Tokyo, and unavailable in India.

### So placement is a statement about disasters

The first line of the callout: **choose replica placement by which failures you must survive.** It is worth working as a table.

| Five replicas placed | Survives a zone | Survives **a city** | Survives **a country** | Commit latency |
|---|:---:|:---:|:---:|---:|
| All in Mumbai, 3 zones | Yes | **No** | No | ~3 ms |
| Mumbai 2, Hyderabad 2, Delhi 1 | Yes | **Yes** | **No** | ~20 ms |
| Mumbai 2, Singapore 2, Tokyo 1 | Yes | Yes | **Yes** | **~65 ms** |

Read the third row against the fourth column: losing all of India leaves Singapore and Tokyo with 3 of 5. **And read it against the last column: every single commit, on every ordinary day, now waits for Singapore.**

That is the trade in its purest form. **You pay for the rare disaster with latency on every write.** A good answer asks what the business needs: *must payments continue if the country is cut off, or must they merely not be lost?*

Note also how replicas are counted. **Never put a majority in one place you want to survive losing.** Three in Mumbai and two in Delhi looks like geographic redundancy, and losing Mumbai stops all writes.

### Not every table deserves it

The second callout. **Offer consistency per table.** A payments company has more than payments:

| Data | Needs | So |
|---|---|---|
| Balances, the ledger | Strong consistency, survive a region | **Cross-region quorum. Pay the latency** |
| User preferences | Correct, rarely written | Regional replicas, stale reads elsewhere |
| Product catalogue | Fine if a minute old | **Bounded-staleness reads from anywhere** |
| Clickstream events | Loss of a few is fine | **Probably not this database at all** |

Putting all four on a five-region quorum would make the last three slow and expensive, to give them a guarantee they never asked for.

### The whole answer, in one minute

> "Rows are split into ranges by primary key, and each range is a Paxos or Raft group replicated across zones or regions, so a majority commit survives failures. Transactions spanning ranges use two-phase commit between range leaders, with prepare and commit records replicated so no single crash blocks them. TrueTime plus commit wait gives timestamps that respect real-time order, which makes lock-free snapshot reads from nearby replicas safe. In a partition only the majority side writes. The costs are write latency and the need to design keys and placement for locality."

### Reading the diagram

The complete system. Draw a line through it that separates one replica of each group from the others and ask: who can still commit? Move the line so that the coordinator's leader is on the small side and ask again. **If you can answer both without hesitating, you have the lesson.**

### What an interviewer will push on

*"A network partition cuts off two of your five regions. What happens?"* The side with a majority of a range's replicas keeps committing, possibly after electing a new leader. The minority refuses writes, to avoid divergent commits, but can serve snapshot reads of older data. Then tie placement to requirements: which failure to survive and what commit latency is acceptable.

> **New words**
> - **Network partition:** a failure that divides machines into groups that cannot communicate with each other.
> - **CP system:** a system that preserves consistency during a partition at the cost of availability for some requests.

### Check yourself

**1. A range has 5 replicas: 3 in region X and 2 in region Y. Region X is lost. Can the range accept writes?**
No. Only 2 of 5 replicas remain, which is not a majority.

**2. During a partition, can a replica on the minority side answer a read?**
It can serve snapshot reads at timestamps it already has complete data for. It cannot guarantee reads of the latest data.

**3. Why not replicate every table across three continents to be safe?**
Every commit would wait for a cross-continent majority, adding significant latency and cost to data that does not need that guarantee.
