## 1
### A small problem that contains a big one

You use a notes app on your phone and your laptop. There is a shared shopping note that says:

```
Buy milk
```

On the metro, with no signal, you open it on your **laptop** and change it to *Buy oat milk*, because you remembered that a guest is coming who cannot have dairy. Earlier, your **phone**, also offline, had a pending edit to the same note: *Buy milk and eggs*.

You get home. Both devices connect and both send their version to the sync server.

**What should the note say?**

### "Obviously, the most recent edit"

It is what everyone says first, and it hides two separate questions.

1. **Which edit was more recent?** To know, you must compare the times of two events that happened on two different machines.
2. **Is "more recent" even the right rule?** If neither device had seen the other's edit, then neither person was responding to the other. Picking one throws away something deliberate, either the eggs or the oat milk.

This lesson takes those in order. Steps 2 to 4 are about knowing what happened before what, and step 5 is about deciding what to do.

### Why this is new

On one computer, ordering events is so easy that you have never thought about it. There is one clock and one sequence of operations. If line 10 ran before line 20, it ran before line 20.

With two machines, three things you relied on are gone:

- **There is no shared clock.** Each device has its own, and they disagree.
- **There is no instant communication.** When the phone makes an edit, the laptop does not know, for a millisecond or for a week.
- **There is no observer who saw both.** The server sees the order in which messages *arrive*, which can be completely unrelated to the order in which things *happened*.

That third one is worth a concrete picture:

```
happened:   laptop edits at 09:10     phone edits at 09:40

arrived:    phone syncs at 10:00:01   laptop syncs at 10:00:03
```

By arrival order, the laptop's edit is newest. In reality it is half an hour older.

### It is the same problem at work

A shopping note sounds trivial, which makes it easy to think about. The identical question appears as:

- two servers writing log lines, and you trying to work out **which error caused which**
- two database replicas accepting an update to the same row
- a "cancel order" message and a "ship order" message **arriving in the wrong order**
- two people editing one document
- a cache receiving the new value and then, late, the old one

### Three different things you might want

It helps to know early that "ordering" is not one requirement. Keep these three apart, because step 5 will ask you to choose between them.

| You want | Meaning | Example |
|---|---|---|
| **Conflict detection** | Tell me whether these two changes were made without knowledge of each other | The shopping note |
| **Causal order** | If B was a response to A, everyone must see A before B | A reply must not appear above the message it replies to |
| **Total order** | Put all events in one sequence that everyone agrees on | Numbering payments in a ledger |

They get more expensive from top to bottom.

### Reading the diagram

A phone, a laptop and a sync server, with each device sending its edit. Each device box already carries two labels: a clock reading, and a pair of numbers in square brackets. Note that the laptop's clock says 10:00:03 and is marked four seconds slow. The clock is the obvious tool and the next step shows why it fails. The numbers in brackets are where we will end up.

### What an interviewer will push on

*"Two users update the same record from different regions. How do you decide which wins?"* Do not say timestamps straight away. Ask whether one update could have seen the other, whether losing either is acceptable and whether there is a single place that could serialise them. Those questions lead to very different designs.

> **New words**
> - **Event:** something that happens at one node, such as an edit, a send or a receive.
> - **Concurrent events:** events where neither could have known about or influenced the other.
> - **Total order:** an arrangement of all events into a single sequence.

### Check yourself

**1. Message A reaches a server before message B. Does that mean A happened first?**
No. Arrival order depends on connectivity and network delay. B may have happened long before A and been delivered late.

**2. A chat app must never show a reply above the message it answers. Which of the three kinds of ordering is that?**
Causal order.

## 2
### Just use the time

Every device has a clock. Stamp each edit with it and keep the newest. This is called **last write wins**, it is implemented in many real systems and it is one line:

```python
if incoming.updated_at > stored.updated_at:
    stored = incoming
```

### Run it

Two edits to our note. In real time, this is what happened:

1. At **10:00:04**, you type *Buy milk* on your **phone**.
2. **One second later**, at 10:00:05, you read that, think again and type *Buy oat milk* on your **laptop.**

The laptop edit is newer and it is the one you want. Now add one ordinary fact: **the laptop's clock is 4 seconds slow.** So it stamps your edit 10:00:01.

```
phone   "Buy milk"      stamped 10:00:04
laptop  "Buy oat milk"  stamped 10:00:01   ← really made later
```

The server compares. 10:00:04 is greater than 10:00:01. **It keeps "Buy milk" and discards your newer edit.**

Look at how this fails. No exception is raised. Nothing is logged. Both devices end up showing the same thing, so sync appears to be working. **You simply find, in the shop, that your note is wrong.** And it would have been wrong every time, for as long as that clock was slow.

### How wrong can clocks be?

More than intuition suggests.

- **They drift.** A clock is a vibrating quartz crystal, and cheap ones gain or lose around a second a day. Temperature changes the rate.
- **They are corrected by jumping.** NTP, the protocol that sets them from the network, may move a clock **backwards.** On such a machine, an event can have an earlier timestamp than the one before it.
- **Servers in one data centre**, well configured, are commonly off from each other by a few milliseconds, and by much more when something is misconfigured.
- **Phones can be off by anything.** Users change the clock to cheat at games. A device with a dead battery can wake up believing it is 2019.

That last one has a nasty form under last write wins. A device whose clock is set a year **ahead** writes a value stamped next December. **For a year, nobody else's edit to that field can ever win.**

### "A few milliseconds is fine, then"

On servers, people reason that skew is small, so it does not matter. Put a number on it. A busy database can handle **ten writes to a hot row in 5 milliseconds.** If two application servers' clocks differ by 5 ms, the order of all ten is up for grabs. **Skew does not need to be large. It only needs to be larger than the gap between events.**

### What clocks are fine for

This is not an argument against timestamps. It is an argument against one use of them.

| Use | Wall clock OK? |
|---|---|
| Showing "edited 5 minutes ago" | **Yes** |
| Expiring a cache entry after an hour | Yes. A few seconds either way is harmless |
| Measuring how long a request took, on one machine | Use the **monotonic clock**, which never jumps |
| **Deciding which of two machines' writes wins** | **No** |
| **Deciding whether a lock is still held** | **No**, not on its own |

In code, the third row is a habit worth having:

```python
start = time.monotonic()      # not time.time()
do_work()
elapsed = time.monotonic() - start
```

`time.time()` can jump backwards during `do_work` and give you a negative duration.

### Can't we just sync the clocks really well?

You can make them much better, and Google went a long way. Spanner uses GPS receivers and atomic clocks in its data centres, and its time API, TrueTime, returns **an interval and not an instant**: "it is now between 10:00:04.001 and 10:00:04.007". To be safe, the database **waits out the uncertainty** before committing, a few milliseconds.

It is a beautiful design, and its lesson supports the callout on this step: even with atomic clocks, you do not get to pretend that two clocks agree. **You get a bound on how much they disagree, and you pay for using it.**

### So stop asking what time it was

Look at our failing example again. To get it right, we never needed to know that it was 10:00:05. We needed to know one thing: **the laptop edit was made by someone who had already seen the phone edit.**

That is a question about what influenced what, and it can be answered with no clock at all. That is the next step.

### Reading the diagram

Same three boxes. Look at the laptop's label: "clock 10:00:03 (4 s slow)". That parenthesis is all it takes. Compare the two clock readings and decide which edit last write wins would keep, then ask whether you would want it to.

### What an interviewer will push on

*"We resolve conflicts using `updated_at` from the client. Problems?"* Client clocks are untrustworthy, so newer edits can be silently lost and a device with a fast clock can block all others. At minimum, stamp on the server. Better, carry a version number so the server can detect that the client edited a stale copy.

> **New words**
> - **Clock skew:** the difference between the readings of two clocks at the same moment.
> - **Clock drift:** a clock running slightly fast or slow, so that its error grows over time.
> - **NTP:** Network Time Protocol, used to synchronise computer clocks.
> - **Monotonic clock:** a clock that only moves forwards, suitable for measuring durations.
> - **Last write wins (LWW):** resolving a conflict by keeping the value with the largest timestamp.

### Check yourself

**1. Server A's clock is 50 ms ahead of server B's. A row is written on A and then, 20 ms later, on B. Under last write wins, which survives?**
A's, the older one. Its timestamp is 30 ms later than B's despite happening first.

**2. You time a function with `time.time()` and occasionally record a negative duration. Why?**
The wall clock was adjusted backwards while the function ran. Use a monotonic clock for durations.

## 3
### A clock made of counting

In 1978 Leslie Lamport published a paper built on a simple observation: **you do not need to know when things happened to know that one happened before another.**

If I send you a letter and you reply to it, then my letter came before your reply. Neither of us needs a watch to be certain of that. The reply *contains* the fact of having seen the letter.

### Happened-before

That intuition becomes three rules. Event A **happened before** event B if:

1. They are on the same device and A came first, or
2. A is the sending of a message and B is the receiving of it, or
3. There is a chain: A before X, and X before B.

If none of those connects them, in either direction, they are **concurrent.**

### The algorithm

Each device keeps one integer, starting at 0. Three rules again:

1. **When you do something, add 1.**
2. **When you send a message, attach your number.**
3. **When you receive a message, set your number to the larger of yours and theirs, then add 1.**

In code, it is genuinely this:

```python
class Lamport:
    def __init__(self):
        self.t = 0

    def event(self):
        self.t += 1
        return self.t

    def receive(self, their_t):
        self.t = max(self.t, their_t) + 1
        return self.t
```

### Trace it on the note

Both devices start at 0. Watch the numbers.

| Step | What happens | Phone | Laptop |
|---|---|---|---|
| 1 | Phone writes *Buy milk* | **1** | 0 |
| 2 | Phone syncs it to the laptop, with "1" attached | 1 | max(0, 1) + 1 = **2** |
| 3 | You read it on the laptop and write *Buy oat milk* | 1 | **3** |
| 4 | Laptop syncs it back, with "3" | max(1, 3) + 1 = **4** | 3 |

*Buy milk* has stamp 1. *Buy oat milk* has stamp 3. **3 is greater, so the oat milk wins, correctly.**

Now notice what did not appear anywhere in that table: **a time.** The laptop's clock could have been four seconds slow or four years slow and nothing would change. Rule 3 is what does it: by receiving stamp 1, the laptop was pushed past it, so anything it wrote afterwards was guaranteed a larger number.

### What it guarantees

> **If A happened before B, then A's number is smaller than B's.**

A reply always has a larger number than the message it answers. That is enough to sort a chat log so replies never appear above their parents.

And if you want a **total** order, one sequence for everything, break ties with the device id: `(3, "laptop")` comes before `(3, "phone")`. Every device sorting by that pair produces the identical list.

### What it does not guarantee

This is the half that interviews test. **The reverse does not hold.** A smaller number does *not* mean it happened before.

Run the other scenario. Both devices are offline and have never exchanged anything.

| What happens | Phone | Laptop |
|---|---|---|
| Phone does five unrelated things, then writes *Buy milk and eggs* | **6** | 0 |
| Laptop, knowing none of it, writes *Buy oat milk* | 6 | **1** |

The phone's edit is 6 and the laptop's is 1. If we apply "larger wins", **the laptop's edit is discarded, because the phone had been busier.** That is an absurd basis for the decision. These two edits are concurrent. Neither person saw the other's.

And here is the real limitation: **looking at 6 and 1, you cannot tell which scenario you are in.** They are consistent with "the laptop's edit came before and led to the phone's" and equally consistent with "they have nothing to do with each other". A single number has thrown that information away.

### When a Lamport clock is the right tool

- You need events in **an order that never contradicts cause and effect**: ordering a chat, or replaying a log
- You need **a deterministic tie-break** that all nodes agree on
- You do **not** need to know whether two events were concurrent

For the shopping note, we do need to know that last thing. So we need slightly more than one number.

### Reading the diagram

Nothing new has been added to the picture. Do the exercise on it instead: ignore both clock readings entirely and imagine each arrow to the server carrying a counter. What would the laptop's counter have to be if it had already received the phone's edit before making its own?

### What an interviewer will push on

*"Event X has Lamport timestamp 5 and event Y has 9. What can you conclude?"* Only that Y did not happen before X. It may be that X happened before Y, or they may be concurrent. If you need to distinguish those, you need vector clocks.

> **New words**
> - **Happened-before:** a relation between events that holds when one could have influenced the other.
> - **Logical clock:** a counter-based mechanism for ordering events without physical time.
> - **Lamport clock:** a logical clock using one integer per node, advanced on each event and on receipt of a higher value.

### Check yourself

**1. Your counter is 4 and you receive a message stamped 10. What is your counter after processing it?**
11: the larger of 4 and 10, plus 1.

**2. Two events have Lamport timestamps 2 and 7. Can they be concurrent?**
Yes. A lower number does not imply that the event happened before the other.

## 4
### One number per device

The problem with a single counter was that it mixed everybody's activity together. The fix is almost mechanical: **keep a separate counter for each device.** That is a **vector clock**, or in storage systems a version vector.

With two devices it is a pair of numbers, `[phone, laptop]`, and it reads as a sentence:

> `[3, 1]` means: *this version includes the first 3 edits from the phone and the first 1 from the laptop.*

Read it that way and the rest follows.

### The rules

1. **When you make an edit, increment your own slot.** Only yours.
2. **When you receive a version, take the larger value in each slot.** You now know everything it knew.

### Scenario A: one edit responded to the other

| Step | What happens | Version |
|---|---|---|
| 1 | Phone writes *Buy milk* | `[1, 0]` |
| 2 | Laptop receives it | laptop now knows `[1, 0]` |
| 3 | You read it on the laptop and write *Buy oat milk* | `[1, 1]` |

Compare the two versions slot by slot:

```
Buy milk       [ 1 , 0 ]
Buy oat milk   [ 1 , 1 ]
                 =   ≥      every slot is at least as big
```

**`[1, 1]` includes everything in `[1, 0]`, and more.** So the second edit was made with knowledge of the first. We say it **dominates.** Keep *Buy oat milk*, safely: its author had seen *Buy milk* and chose to change it.

### Scenario B: both edited offline

Same starting point, empty. Neither device syncs first.

| Step | What happens | Version |
|---|---|---|
| 1 | Phone writes *Buy milk and eggs* | `[1, 0]` |
| 2 | Laptop, having seen nothing, writes *Buy oat milk* | `[0, 1]` |

Compare:

```
Buy milk and eggs   [ 1 , 0 ]
Buy oat milk        [ 0 , 1 ]
                      >   <     each is ahead in one slot
```

The first has a phone edit that the second has not seen. The second has a laptop edit that the first has not seen. **Neither includes the other. They are concurrent.**

This is the answer a Lamport clock could not give. **The system now knows that it does not know**, and that picking either would destroy someone's work.

### The whole comparison, in code

```python
def compare(a, b):
    devices = a.keys() | b.keys()
    a_ahead = any(a.get(d, 0) > b.get(d, 0) for d in devices)
    b_ahead = any(b.get(d, 0) > a.get(d, 0) for d in devices)

    if a_ahead and b_ahead: return "concurrent"
    if a_ahead:             return "a is newer"
    if b_ahead:             return "b is newer"
    return "same"
```

Four outcomes, and they are exhaustive. It is worth being able to write this on a whiteboard.

### It is the same idea as git

If this feels familiar, it should. If your branch contains all of mine plus more commits, git fast-forwards: **dominates.** If we each have commits the other lacks, git says the branches have diverged and asks for a merge: **concurrent.** Git tracks it with a graph of commits and not a vector, and the question is identical.

### Then what do you do with a conflict?

Detecting it is half the job. The options, roughly in order of effort:

- **Keep both and ask the user.** "This note was edited in two places." Honest and simple. Dropbox's "conflicted copy" files are this
- **Merge with knowledge of the data.** For a shopping list, taking the union of items gives *milk, eggs, oat milk*. Often right, occasionally silly
- **Use a data type that merges by itself.** That is a CRDT, and it is the next lesson
- **Fall back to last write wins, deliberately**, for fields where losing an edit does not matter, such as a note's colour

The important shift is that the last one is now **a choice made knowingly, per field**, and no longer an accident applied to everything.

### The cost

One counter per participant, stored with every value. For your two devices, trivial. For a document touched by 50,000 browser sessions, each with its own id, the vector is larger than the document. So systems keep vectors per **replica server** and not per client, and prune entries for participants that are long gone.

And for the common case of a web app with one server, there is a much lighter version of the same idea, which you have probably used: **a version number on the row.**

```sql
UPDATE notes SET body = $1, version = version + 1
WHERE id = $2 AND version = $3;   -- zero rows: conflict
```

*Apply my edit only if nobody has changed it since I read it.* That is conflict detection with one integer, and it works because one server is assigning the versions.

### Reading the diagram

A new box: compare, fed by the sync server. Now use the labels that have been there since step 1: the phone's `[1,0]` and the laptop's `[0,1]`. Put them into the comparison by hand. Which of the two scenarios is this?

### What an interviewer will push on

*"Version A is `{x:3, y:1}` and version B is `{x:2, y:4}`. Which is newer?"* Neither. A is ahead on x and B is ahead on y, so they are concurrent and need merging. Then say how you would merge for the data in question.

> **New words**
> - **Vector clock / version vector:** a set of counters, one per participant, recording how much of each participant's history a version includes.
> - **Dominates:** one vector is at least as large as another in every slot and larger in at least one.
> - **Optimistic concurrency control:** allowing edits without locking and rejecting a write if the data changed since it was read.

### Check yourself

**1. Compare `[2, 5]` and `[2, 3]`.**
`[2, 5]` dominates. It includes everything in `[2, 3]` plus two more events from the second participant.

**2. Compare `[4, 0]` and `[3, 1]`.**
Concurrent. The first is ahead in the first slot and the second is ahead in the second.

## 5
### Or ask one machine

After two steps of logical clocks, it is worth saying something deflating: **a great many systems solve ordering by refusing to have the problem.**

Send every change through one server, and let it number them as they arrive:

```sql
INSERT INTO events (doc_id, body)
VALUES ($1, $2)
RETURNING seq;    -- 8812, then 8813, then 8814
```

Change 8813 comes after 8812. Everyone agrees, because one place decided. That is a **total order**, with no vectors, no merging and nothing to explain to a new colleague.

### What you give up

- **You must reach the server.** Offline edits cannot be ordered until they connect.
- **Every write pays the round trip**, which is far for some users.
- **The sequencer is a bottleneck and a dependency.** In practice it is made highly available with consensus, and partitioned, one sequence per document or per account, so that no single counter carries everything. Kafka's offsets within a partition are exactly this.

And note what the number means: **the order in which the server received things.** For the offline laptop edit that arrived late, that may not be the order in which people acted. A total order is *an* order everyone agrees on. It is not necessarily *the* true one.

### A useful hybrid

There is one more design you should recognise by name, because it is used in several databases. A **hybrid logical clock**, HLC, combines the two earlier ideas: a timestamp made of **wall-clock time plus a Lamport-style counter.**

```
(10:00:05.120, 0)     an event
(10:00:05.120, 1)     a later event it caused, same millisecond
(10:00:05.121, 0)     later still
```

It never goes backwards, it respects cause and effect like a Lamport clock **and it stays close to real time**, so "show me everything from around 10:00" still works and a human can read a log. CockroachDB and MongoDB use ideas of this kind.

### Choosing

This is the table to carry into an interview. Start from what the feature needs.

| You need | Use | Example |
|---|---|---|
| One agreed sequence, and clients are online | **Server-assigned sequence numbers** | Messages in a chat channel, a ledger |
| To reject an edit made against a stale copy | **A version number on the row** | An admin form that two people have open |
| Replies never before their causes, across nodes | **Lamport or hybrid logical clocks** | Event replication between services |
| To detect edits made independently | **Version vectors** | Multi-device sync, multi-region stores |
| Independent edits to merge automatically | **CRDTs** | Offline-first notes, collaborative editors |
| To show a human when something happened | **The wall clock**, happily | "Edited yesterday" |

### Apply it to a whole product

Take a chat app and notice that it uses several at once:

- The order of messages in a channel: **server sequence number** per channel
- "Sent at 9:41" under each message: **wall clock**
- Editing a message from two devices: **version number**, reject the stale one
- A draft that syncs between your devices while offline: **version vector**, keep both on conflict
- How long the send took, for metrics: **monotonic clock**

Five kinds of time in one feature. **Saying which one each part needs, and why, is what mastery of this topic sounds like.**

### Bugs to recognise in the wild

Once you know this lesson, certain bug reports become quick to diagnose:

| Report | Likely cause |
|---|---|
| "My edit disappeared after sync" | Last write wins on client timestamps |
| "The reply shows above the question" | Sorting by timestamps from different machines |
| "One user's value can't be overwritten" | A device with a clock far in the future |
| "Pagination skips some new rows" | Paginating on `created_at`, where rows can commit out of timestamp order |
| "Logs show the response before the request" | Clock skew between two hosts. Use trace ids for causality |

### The answer in thirty seconds

> "I wouldn't order anything across machines by wall clock if correctness depends on it, because skew silently loses writes. For a chat channel I'd let the server assign a sequence number per channel, which gives a total order. For offline edits from several devices I need to detect concurrency, so I'd use version vectors and either merge or surface the conflict. Timestamps are still there, for display."

### Reading the diagram

The whole picture. Take the note through it one last time, twice: once where you read the phone's edit on the laptop before changing it, and once where both were made on the metro. The system should behave differently in the two cases. Point at the box that makes that possible.

### What an interviewer will push on

*"How does a chat app guarantee everyone sees messages in the same order?"* Route all messages for a channel through one partition that assigns increasing sequence numbers, and have clients render by sequence and detect gaps. Mention that order across different channels is not needed, which is what lets it scale.

> **New words**
> - **Sequencer:** a component that assigns increasing numbers to events, defining their order.
> - **Hybrid logical clock (HLC):** a timestamp combining physical time with a logical counter.
> - **Causal order:** an ordering in which every event appears after the events that could have influenced it.

### Check yourself

**1. You need invoice numbers that are unique and increasing for each company. Which tool?**
A server-assigned sequence per company, in one database transaction. Logical clocks are the wrong tool.

**2. Why does Kafka guarantee order only within a partition?**
Each partition is its own sequence, assigned by one leader. A single order across all partitions would need one sequencer for everything and would not scale.

**3. An interviewer says "just use NTP so the clocks agree". Your reply?**
NTP reduces skew and cannot remove it, and it can move clocks backwards. Any events closer together than the remaining skew can still be ordered wrongly.
