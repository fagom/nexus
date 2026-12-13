## Why "just use timestamps" fails

Ordering events matters everywhere: which write wins, whether a message came before its reply, whether a lease has expired, which log line happened first during an incident. The obvious approach is to stamp everything with the machine's clock and sort. But physical clocks in a distributed system are unreliable:

- **Drift**: quartz oscillators drift by tens of parts per million, i.e. seconds per day, so clocks are synchronised with **NTP**, typically to within a few milliseconds in a data centre, and much worse over the internet.
- **Jumps**: NTP corrections can move a clock **backwards**; VM migrations and leap seconds cause jumps and smears.
- **Pauses**: a process can stop for seconds (GC, VM pause) between reading the clock and acting on it.

So timestamps from different machines can't reliably order events that happen within a few milliseconds of each other, and **last-writer-wins by wall-clock time can silently discard newer writes** when the newer writer's clock is behind.

Rule: use a **monotonic clock** (it never goes backwards) to measure durations and timeouts on one machine; use wall-clock time only for human display and coarse ordering; use **logical clocks** when correctness depends on order.

## Happens-before

Lamport defined **happens-before** (→): a → b if a and b happen on the same process in that order, or a is sending a message and b is receiving it, or by transitivity. Events where neither happened before the other are **concurrent**: no information could have flowed between them, so no order between them is "true".

## Lamport clocks

Each process keeps a counter: increment it on every event; attach it to every message; on receipt, set `counter = max(local, received) + 1`.

Guarantee: if a → b then L(a) < L(b). Pairing the counter with a process id gives a **total order** consistent with causality, which is useful for things like totally ordered broadcast or deterministic tie-breaking. But the converse doesn't hold: L(a) < L(b) doesn't tell you whether a caused b or they were concurrent.

## Vector clocks

Each process keeps a vector of counters, one per process. It increments its own entry on each event, sends the whole vector, and on receipt takes the element-wise max, then increments its own.

Comparing two vectors tells you exactly one of: a before b, b before a, or **concurrent**. That's what you need to detect conflicting updates. Dynamo-style stores used version vectors to keep **both** concurrent versions (siblings) for the application to merge, rather than silently dropping one. The cost is vector size growing with the number of writers, so systems prune entries or use dotted version vectors.

## Hybrid logical clocks (HLC)

HLC combines a physical timestamp with a logical counter: the timestamp stays close to wall-clock time (useful for humans and for "read as of 10:00"), never goes backwards, and still captures causality like a Lamport clock. CockroachDB, YugabyteDB and MongoDB use HLC-style timestamps to order transactions across nodes.

## TrueTime: bounding uncertainty

Google Spanner's **TrueTime** API returns an *interval* `[earliest, latest]` guaranteed to contain the true time, using GPS receivers and atomic clocks in each data centre to keep the uncertainty ε to a few milliseconds. A transaction picks a commit timestamp and then **waits out the uncertainty** ("commit wait", ~2ε) before making the commit visible. Any transaction that starts afterwards is guaranteed a larger timestamp, which gives **external consistency** (linearisable transactions) globally. The insight: you can't eliminate clock uncertainty, but if you can **bound** it you can wait it out.

## Worked example: a shared to-do list

Two devices edit the same item while offline: phone sets the title to "Buy milk" at 10:00:05 (phone clock), laptop sets it to "Buy oat milk" at 10:00:03 (laptop clock, which is 4 s slow; the edit actually happened 2 s *after* the phone's).

- **Last-writer-wins by wall clock** keeps "Buy milk", losing the genuinely newer edit, silently.
- **Version vectors** show the edits are **concurrent** (neither saw the other), so the system keeps both and asks the user, or applies a deterministic merge rule.
- **HLC** timestamps would at least never order a reply before the message it replies to, and keep timestamps close to real time for display.

For collaborative data types that merge automatically, see the CRDTs lesson.

## What interviewers probe

- **Mid level:** why clocks on different machines disagree; monotonic vs wall clocks.
- **Senior:** happens-before, Lamport vs vector clocks, the dangers of last-writer-wins, and fencing tokens instead of time-based leases.
- **Staff:** HLC and TrueTime trade-offs in distributed databases, what ordering guarantees your system actually offers to users, and how clock assumptions show up in leases, caches, TTLs and audit logs.
