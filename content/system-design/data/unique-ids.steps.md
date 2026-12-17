## 1
### A problem you have never had to think about

On one database, giving every order a unique number is free. You write `id bigserial` and the database keeps a counter:

```
order 1
order 2
order 3
```

One counter, in one place, handing out the next number. It cannot produce a duplicate. Now grow the company and see how that sentence breaks.

### Three ways it breaks

**You shard the database.** There are now four databases, each with its own counter, and each starts at 1:

```
shard A: order 5513   Priya's headphones
shard B: order 5513   Rahul's laptop
```

Two different orders with the same id. A customer service agent searches for order 5513 and refunds the wrong one.

**You point all four at one shared counter.** That fixes the duplicates. But now every order, on every shard, waits for a round trip to the same server. You sharded to stop depending on one machine, and have just put one machine back in the middle of every write. **If it is down, nobody can order anything.**

**You go to two regions.** The counter is in Virginia and a server in Mumbai needs an id. That is 200 ms of waiting, per order, to receive a number.

### "Then use random ids"

The obvious escape is a UUID: 128 bits, almost all random.

```
9f1c2e7a-4b3d-4e8f-a1c6-7d2b9e0f5a83
```

Any machine can make one, instantly, with no coordination. The chance of two colliding is so small that you can ignore it. This genuinely solves uniqueness, and for many systems it is a fine answer.

It has a cost that surprises people, and it comes from the database index.

### Why random ids hurt a B-tree

A primary key index is kept **sorted**. Watch where new rows go in each case.

With increasing ids, every new row belongs **at the end**:

```
[ 1 2 3 ] [ 4 5 6 ] [ 7 8 9 ] [ 10 11 12 ← new ]
                                 same page, in memory
```

With random ids, every new row belongs **somewhere else**:

```
[ 0a.. 1f.. ] [ 3c.. 58.. ] [ 7e.. 9b.. ] [ c2.. f4.. ]
    ← new                        ← new         ← new
```

While the index is small and fits in memory, you will not notice. Once it is larger than memory, **each insert has to read some random page from disk first**, pages split all over the tree, and insert throughput can fall several times over. Teams tend to discover this a year in, when the table gets big.

### Write down what we actually want

Before looking at solutions, list the requirements. In an interview, this list is half the answer.

1. **Unique** across all machines. Non-negotiable.
2. **No central bottleneck.** Generating an id should not need a network call.
3. **Roughly in time order**, so inserts go to the end of the index and "newest first" is cheap.
4. **Compact.** 64 bits fits in a `bigint`, and ids are copied into every index and foreign key.

A database counter gives 1 (on one machine), 3 and 4, and fails 2. A random UUID gives 1 and 2, and fails 3 and 4. **The interesting designs get all four.**

### Reading the diagram

Three generators, 7, 8 and 9, running on different machines, with no arrows between them. That absence is the requirement: each must hand out ids without asking the other two.

### What an interviewer will push on

*"What's wrong with just using UUIDs?"* Do not say "nothing" or "they're bad". Say: they solve uniqueness without coordination, they are 16 bytes against 8, and fully random ones have poor locality in a B-tree primary key. Then add that UUIDv7 puts a timestamp first and largely fixes the locality problem.

> **New words**
> - **Primary key:** the column that uniquely identifies a row.
> - **Sequence (auto-increment):** a database counter that hands out the next integer.
> - **UUID:** universally unique identifier. A 128-bit id that can be generated independently on any machine.
> - **Locality:** how close together related or consecutive items are stored.

### Check yourself

**1. You shard a table into 8 databases and keep each one's auto-increment id. What breaks?**
Ids are no longer unique across the system. Different shards issue the same numbers.

**2. Why can switching a large table's primary key from a counter to random UUIDs slow down inserts?**
New rows land in random places in the sorted index, so inserts touch pages all over it, many of which must be read from disk.

## 2
### The idea: build the id out of things that are already different

How can three machines produce unique numbers without talking to each other? Think of how a car registration plate works. An office in Pune does not phone Delhi before issuing a plate, because **the plate begins with a code for the office.** Each office only has to avoid repeating itself.

We do the same, with three ingredients:

1. **When** was this id made?
2. **Which machine** made it?
3. **How many** has this machine already made in this same millisecond?

Two ids can only be equal if all three are equal. And that cannot happen.

### Laying it out in 64 bits

This design was made famous by Twitter under the name **Snowflake**. A 64-bit integer is divided into fields:

```
 0 | 41 bits             | 10 bits    | 12 bits
   | milliseconds since  | machine id | sequence
   | a chosen start date |            |
 ^ sign bit, unused
```

Each field's size is a decision, and you can reason about all of them:

| Field | Bits | Can hold | What that means |
|---|---|---|---|
| Timestamp | 41 | 2^41 milliseconds | **About 69 years** from your start date |
| Machine id | 10 | 2^10 = 1,024 | Up to 1,024 generators at once |
| Sequence | 12 | 2^12 = 4,096 | **4,096 ids per millisecond, per machine** |

4,096 a millisecond is about 4 million ids a second from a single generator.

### Follow three orders

Generator 7 receives two orders in the same millisecond, and generator 9 receives one in that millisecond too.

| Order | Timestamp | Machine | Sequence |
|---|---|---|---|
| First, on 7 | 19:04:11.382 | 7 | 0 |
| Second, on 7 | 19:04:11.382 | 7 | **1** |
| One on 9 | 19:04:11.382 | **9** | 0 |

The first two share time and machine, and **the sequence tells them apart.** The first and third share time and sequence, and **the machine tells them apart.** An order one millisecond later differs in the timestamp. All unique, and no messages were exchanged.

### The code

It is short enough to write on a whiteboard:

```python
def next_id(self):
    now = current_millis()
    if now == self.last_ms:
        self.seq = (self.seq + 1) & 4095
        if self.seq == 0:              # used all 4,096
            now = wait_for_next_milli(now)
    else:
        self.seq = 0
    self.last_ms = now
    return ((now - EPOCH) << 22) \
         | (self.machine << 12)  \
         | self.seq
```

`<< 22` shifts the timestamp left to make room for the 10 + 12 bits below it. `|` combines the three fields into one number. (A real one also holds a lock, and handles the clock going backwards, which is step 4.)

### Why the timestamp goes first

This is the detail that makes the design good. The timestamp occupies the **highest** bits, so it dominates when two ids are compared. Therefore **an id made later is a larger number.**

That gives us requirement 3 for free:

- New rows go to the end of the B-tree
- `ORDER BY id DESC` is approximately "newest first"
- You can tell roughly when something was created by looking at its id

"Roughly", because different machines' clocks differ by a few milliseconds. **It is time-ordered, not strictly ordered.** If you need to know for certain which of two events happened first, these ids are not the tool.

### Score it against the list

| Requirement | Snowflake id |
|---|---|
| Unique across machines | Yes, given unique machine ids and a sane clock |
| No central bottleneck | Yes, it is arithmetic |
| Roughly time-ordered | Yes |
| Compact | Yes, 64 bits |

Notice the two conditions in the first row. **"Given unique machine ids" is step 3, and "a sane clock" is step 4.** The design has exactly two assumptions, and the rest of the lesson is defending them.

### A practical trap with JavaScript

JavaScript numbers are exact only up to 2^53. A 64-bit id sent to a browser as a JSON number will be **silently rounded to a different id.** Send these ids to clients as strings. This has bitten a great many teams.

### Reading the diagram

Generator 8 produces one 64-bit id. Read the id left to right as time, then machine, then sequence, and you can reconstruct the whole lesson from it.

### What an interviewer will push on

*"Your service needs 10 million ids a second per machine. Does this layout work?"* Do the arithmetic: 12 sequence bits give about 4 million a second. You would take bits from another field, fewer machine bits or a coarser timestamp, or run several generators per machine. Being willing to re-budget the bits is the point of the question.

> **New words**
> - **Snowflake id:** a 64-bit id composed of a timestamp, a machine id and a per-millisecond sequence number.
> - **Epoch:** the chosen start date from which the timestamp counts.
> - **Bit shift (`<<`):** moving the bits of a number left, used to pack several values into one integer.

### Check yourself

**1. Two Snowflake ids were generated in the same millisecond on the same machine. What makes them different?**
The sequence number, which increments for each id within a millisecond.

**2. Why put the timestamp in the highest bits and not the lowest?**
So that ids sort by creation time. With the timestamp low, ids would sort by machine or sequence and inserts would scatter.

## 3
### The assumption we slipped in

Everything in the previous step relied on this: **no two running generators have the same machine id.**

See what happens if they do. Two servers both believe they are machine 7, and both take an order in the same millisecond:

| | Timestamp | Machine | Sequence | Resulting id |
|---|---|---|---|---|
| Server X | 19:04:11.382 | 7 | 0 | 7281994411003 |
| Server Y | 19:04:11.382 | 7 | 0 | **7281994411003** |

Identical. And nothing about either server looks wrong. You find out when an insert fails on a duplicate key, or, much worse, when the two rows go to different shards and **nothing fails at all.**

So the question is: who decides which server is 7?

### Ways that go wrong

**A number in a config file.** Works until someone copies the file to set up a new server, or autoscaling starts twelve instances from the same image. All twelve are machine 7.

**Derive it from the IP address.** Better, but only 10 bits fit, so two different addresses can reduce to the same number. And addresses are reused.

**Pick a random number at start-up.** With 1,024 possible values, it feels safe. It is the birthday problem: **with just 40 servers, the chance that some two have picked the same number is over 50%.**

### The way that works: lease one

Keep a small, reliable coordination service, such as etcd or ZooKeeper, whose whole job is to give consistent answers to questions like "is this taken?". At start-up:

1. The new server asks: **"give me a machine id nobody is using."**
2. The coordinator atomically assigns it 7 and records that 7 is taken.
3. The assignment is a **lease**: it is valid for, say, 30 seconds, and the server renews it every 10 while it is alive.
4. If the server crashes, it stops renewing, the lease expires and 7 eventually becomes available again.

It is a hotel room key. You are given a room nobody else has, for a limited time, and you keep it by staying checked in.

### "Isn't that the central bottleneck we were avoiding?"

This is the right objection, and the answer is in **how often** it is used.

| | Calls to the coordinator |
|---|---|
| A central counter | One **per id**: 40,000 a second |
| A leased machine id | One **at start-up**, then a tiny renewal every few seconds |

Generating an id is still pure local arithmetic. The coordinator is on the control path, not the request path. **This pattern, coordinate rarely to earn the right to work independently, appears all over distributed systems.**

### The dangerous edge: a lease you no longer hold

One case deserves care, and it makes a good interview discussion.

1. Server X holds id 7.
2. X freezes for 45 seconds, in a long garbage collection pause.
3. Its 30-second lease expires. A new server, Y, is given id 7.
4. **X wakes up, and as far as it knows it is still machine 7.** It starts issuing ids, alongside Y.

The defence: the generator must track when its lease expires **on its own clock** and refuse to issue ids if it cannot show that the lease is still valid, with a safety margin.

```python
if monotonic() > self.lease_expires - MARGIN:
    raise NotSafeToGenerate()
```

And the coordinator should wait a little beyond expiry before handing the same number to anybody else.

### A very practical variant

On Kubernetes, a StatefulSet names its pods `ids-0`, `ids-1`, `ids-2`, and guarantees one pod per name. **The number in the name can be the machine id**, with no extra service to run. It is worth mentioning when the platform offers it.

### Reading the diagram

A new box above the generators: etcd, labelled "leases machine ids", with one arrow down to each generator. Those arrows are used at start-up. When generator 8 produces an id, no arrow to etcd is involved.

### What an interviewer will push on

*"etcd is down. Can you still take orders?"* Yes, for a while: running generators already hold their ids and need nothing per request. New generators cannot start, and existing ones must stop once they can no longer renew their leases. So a short coordinator outage is invisible, a long one is not, and you would set the lease duration with that in mind.

> **New words**
> - **Coordination service:** a small, strongly consistent store used for locks, leases and configuration, such as etcd or ZooKeeper.
> - **Lease:** a grant of ownership that expires unless it is renewed.
> - **GC pause:** a period during which a program is frozen while its runtime reclaims memory.
> - **Control path / request path:** work done occasionally to manage the system / work done on every user request.

### Check yourself

**1. An autoscaler launches 20 instances from one image with `MACHINE_ID=7` baked in. What happens?**
All 20 believe they are machine 7 and will generate colliding ids. The id has to be assigned per running instance.

**2. Why does a lease expire instead of being held until the server releases it?**
Because a crashed server never releases anything. Expiry lets the id be reclaimed without its cooperation.

## 4
### The other assumption

The timestamp comes from the server's clock. And the design quietly assumed something that sounds too obvious to state: **that time goes forward.**

On a computer, it does not always.

### How a clock goes backwards

A server's clock is driven by a cheap crystal that runs slightly fast or slow. A service called **NTP** periodically compares it against accurate time servers and corrects it. If the clock had drifted *fast*, the correction is to **move it back.**

```
what the clock said:   11.380  11.381  11.382  11.383
                                          │
                              NTP: you're 5 ms fast
                                          ↓
what it says next:     11.378  11.379  11.380  11.381  11.382
```

Read the second line. **This machine is about to live through 11.380, 11.381 and 11.382 for the second time.**

Other causes exist: a virtual machine resuming after being paused, a misconfigured time source, someone setting the clock by hand.

### Why that breaks everything

Trace it with our generator, machine 7.

1. At 11.382, the first time, it issued an id with timestamp 11.382, machine 7, sequence 0.
2. The clock is corrected back by 5 ms.
3. A few milliseconds later the clock reads 11.382 **again.** The generator sees a millisecond different from the last one it used, so it resets the sequence to 0.
4. It issues: timestamp 11.382, machine 7, sequence 0.

**That is the same id it issued at step 1.** One machine, holding its lease properly, running correct-looking code, has just produced a duplicate.

### The check

The generator already remembers the last millisecond it used. So compare:

```python
now = current_millis()
if now < self.last_ms:
    behind = self.last_ms - now
    if behind <= 10:
        sleep(behind / 1000)      # small: wait it out
        now = current_millis()
    else:
        alert_and_refuse()        # large: something is wrong
```

And then choose a policy. There are three reasonable ones:

| Policy | What it does | Good | Bad |
|---|---|---|---|
| **Wait** | Pause until the clock catches up | Simple, keeps ids honest | Requests stall for the duration |
| **Refuse** | Return an error | Never wrong | That generator is unavailable, so callers need another |
| **Keep counting** | Keep using `last_ms` and advance the sequence | No pause | Ids drift from real time, and the sequence can run out |

A sensible combination: **wait for small jumps, refuse and alert for large ones.** A 3 ms correction is normal. A clock that is suddenly 40 minutes behind means the machine is broken and should be taken out of service.

### And across a restart

One more hole. The generator crashes and restarts, and **`last_ms` was in memory.** If the clock stepped back while it was down, the check above has nothing to compare against. Production implementations either persist the last used timestamp periodically, or wait out a safety interval at start-up before issuing anything.

### A general lesson hiding here

This is your first meeting with a theme that returns later in the course: **wall-clock time on a computer is an estimate.** Different machines disagree, and one machine can disagree with its own past. Two habits follow:

- To measure **how long** something took, use a monotonic clock, which never goes backwards. `time.monotonic()` in Python, `System.nanoTime()` in Java.
- To decide **which event happened first** across machines, do not compare wall clocks. Use a version number, a log position or some other counter.

### The other thing these ids do: talk

A time-ordered id is readable, including by people outside your company.

- **It reveals when the record was created.** Anyone who sees a user id can tell when that account was made.
- **It can reveal volume.** With plain sequential ids it is much worse: place an order on Monday and get 1,004,200, place one on Friday and get 1,009,200, and you know the company took about 5,000 orders that week. Competitors do this.
- **It is partly predictable.** So an id must never be the only thing protecting a resource. `GET /invoices/7281994411003` must check that the caller owns that invoice, and a password reset link needs a separate random token.

A common pattern is to use a time-ordered id internally, for the index, and a separate random public id in URLs.

### Reading the diagram

The same picture as the previous step, because nothing new is added. This step is about what generator 8 must do when the number coming from its own clock is smaller than the last one it saw.

### What an interviewer will push on

*"A Snowflake generator started returning duplicate-key errors after a data centre maintenance window. Theories?"* Two good ones, and say how you'd confirm each: clocks stepped backwards when the machines came back and were re-synced, which would show in the NTP logs, or machine ids were reassigned while old processes were still alive, which would show in the lease history.

> **New words**
> - **NTP:** Network Time Protocol. How machines keep their clocks close to real time.
> - **Clock drift:** the gradual divergence of a clock from the true time.
> - **Monotonic clock:** a clock that only moves forward, suitable for measuring durations.

### Check yourself

**1. A generator's clock jumps back 2 seconds. It has no check for this. What can happen?**
It re-enters milliseconds it has already used and can issue ids identical to ones issued before the jump.

**2. A download link for a private invoice contains only the invoice's Snowflake id. What is wrong?**
The id is partly predictable and is not a secret. Access must be authorised, or the link must carry an unguessable token.

## 5
### There is no single best answer, and that is the answer

You now understand the mechanism. The last skill is choosing, because Snowflake is one of several good designs and often more than you need. There are four worth knowing.

### Option 1: the database's own counter

```sql
id bigint GENERATED ALWAYS AS IDENTITY
```

One database, not sharded, a few thousand inserts a second? **Use this and move on.** It is correct, tiny, ordered and free. Proposing a distributed id service for a system like that is a small red flag in an interview.

### Option 2: UUIDv7

A newer standard form of UUID. The first 48 bits are a millisecond timestamp and most of the rest is random:

```
01939d2e-4f1a-7c3b-9e2d-5a8f6b1c0d47
└─ time ────┘ └──── random ─────────┘
```

- Any machine can make one, with **no machine ids, no coordinator, no leases**
- Roughly time-ordered, so B-tree inserts stay at the end
- Support in languages and databases is now common

The costs: 16 bytes against 8, and it is longer to read out on the phone. **For most new systems that need ids from several machines, this is the best default.**

### Option 3: Snowflake

What we built. Choose it when **64 bits matters** (billions of rows, ids repeated in many indexes) or you want very high throughput with a compact id. You take on machine id assignment and clock handling.

### Option 4: lease a block of numbers

Keep the central counter, but stop asking it for one number at a time. **Ask for a thousand.**

```python
def next_id(self):
    if self.next >= self.limit:
        self.next = db.reserve_block(size=1000)
        self.limit = self.next + 1000
    self.next += 1
    return self.next - 1
```

Server A takes 1 to 1,000 and hands those out from memory. Server B takes 1,001 to 2,000. The database is contacted **once per thousand ids**, so it is no longer a bottleneck, and the numbers stay short.

The costs: if A crashes after using 3, the other 997 are never used, so there are gaps. And ids are not in time order across servers. It suits things like short codes for a URL shortener.

### Side by side

| | DB counter | UUIDv7 | Snowflake | Leased blocks |
|---|---|---|---|---|
| Size | 8 bytes | 16 bytes | 8 bytes | 8 bytes |
| Network call per id | Yes, to the DB | **No** | **No** | 1 per block |
| Time-ordered | Yes | Roughly | Roughly | No |
| Extra infrastructure | None | **None** | Machine id assignment | One counter table |
| Depends on clocks | No | Loosely | **Yes** | No |
| Guessable | Very | Hard | Partly | Very |

### Three questions that pick one

1. **Do you need them sorted by time?** If not, leased blocks or even random ids are fine.
2. **How short must they be?** If 16 bytes is fine, UUIDv7 saves you all the coordination. If it must fit in a `bigint`, Snowflake or blocks.
3. **Will outsiders see them, and would guessing one matter?** If yes, do not expose a sequential or time-based id. Use a random public id.

### Run the questions on real cases

| System | Choice | Because |
|---|---|---|
| Internal admin tool, one Postgres | DB counter | Nothing else is needed |
| Orders in a new sharded service | UUIDv7 | Independent generation, index-friendly, no infrastructure |
| Messages in a chat app, hundreds of billions | Snowflake | 8 bytes saved per row and per index entry is real money, and time order is wanted |
| URL shortener codes | Leased blocks, then encoded in base62 | Short matters most |
| Password reset token | **None of these** | It must be a cryptographically random secret |

The last row is there on purpose. An identifier and a secret are different things.

### How to say it in an interview

> "I need ids generated on many app servers, roughly time-ordered for index locality, and I don't have a hard 64-bit constraint, so I'd use UUIDv7. No coordinator and nothing on the write path. If storage became the concern I'd move to Snowflake and accept running machine-id leases and clock-skew handling. These won't be used as access tokens."

Requirements, a choice, the price of the alternative, and a boundary.

### Reading the diagram

The full Snowflake arrangement, as a reminder of what that option costs in moving parts: a coordinator, leases and three generators. When you compare it with UUIDv7, whose diagram would be three boxes and nothing else, the trade becomes easy to remember.

### What an interviewer will push on

*"Product wants invoice numbers with no gaps, because the auditor requires it."* This is a deliberately different requirement, and none of the fast schemes meet it. Gapless numbering needs a single serialised counter, incremented in the same transaction that creates the invoice. Accept the bottleneck, note that invoice volume is usually modest, and keep it separate from the technical primary key.

> **New words**
> - **UUIDv7:** a UUID format whose leading bits are a millisecond timestamp, making ids roughly time-ordered.
> - **Block allocation:** reserving a range of ids in one call and handing them out locally.
> - **Base62:** writing a number using digits and upper and lower case letters, to make it shorter.

### Check yourself

**1. You want ids generated on mobile devices while offline and synced later. Which option?**
UUIDv7 or another UUID. It needs no coordinator and no assigned machine id.

**2. A leased-block generator crashes and the next order's id is 997 higher than the last. Is this a bug?**
No. The unused part of the block is lost. Uniqueness holds and gaps are expected.

**3. Name the requirement that rules out every distributed scheme here.**
Gapless, strictly sequential numbering. That needs one serialised counter.
