---
title: Clocks and order
level: staff
minutes: 15
summary: Which of the two happened first? Computers' clocks lie, only by a little, but enough to delete the wrong change.
outcomes:
  - Explain why timestamps from different machines can't be compared
  - Order events with a Lamport clock
  - Tell "happened at the same time" from "happened one after the other"
key_points:
  - Every computer has its own time. It runs fast or slow, and is sometimes set back.
  - '"The latest timestamp wins" can throw away the newer change.'
  - Logical clocks don't count seconds but causes. That's often what you really want to know.
  - For durations within a machine, use the clock that never runs backwards.
references:
  - {kind: video, title: "Distributed Systems 4.1: Logical time", url: "https://www.youtube.com/watch?v=x-D8iFU1d-o", source: Martin Kleppmann, minutes: 24, why: "Lamport and vector clocks in a calm lecture with examples."}
  - {kind: paper, title: "Time, clocks, and the ordering of events in a distributed system", url: "https://lamport.azurewebsites.net/pubs/time-clocks.pdf", source: Leslie Lamport, minutes: 40, why: "The paper of 1978 that started it all. One of the most cited in computer science, and readable."}
  - {kind: article, title: How to do distributed locking, url: "https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html", source: Martin Kleppmann, minutes: 20, why: "A practical case in which trusting the clock leads to lost data."}
interview:
  - q: Why is "last write wins" dangerous?
    level: staff
    a: Because "last" is decided by timestamps that come from different computers. If one is 200 ms fast, its older change beats a newer one from another machine. The user saves, gets a confirmation, and the change is gone, without any error. It's all right for data where a loss doesn't matter, such as a cache. Otherwise I let one place decide the order, use version numbers, or keep both versions and merge them.
  - q: What does Spanner do differently with TrueTime?
    level: staff
    a: It doesn't claim to know the exact time but gives an interval in which the true time is certain to lie, usually a few milliseconds wide, thanks to GPS and atomic clocks in the data centres. When a transaction gets its timestamp, Spanner waits until this interval has definitely passed before confirming. After that, every later transaction gets a larger timestamp, anywhere in the world. So it buys a true global order with a short wait.
---
Two witnesses. One says: "I saw him leave at 8:03 p.m." The other: "I saw the light go out at 8:02." So the light went out first, and then he left?

Only if both their watches are right. If the second one is two minutes slow, it's **the other way round**.

Every good detective would check the watches first. Most programs don't.

## Every clock lies

Each computer has a small quartz that drifts, depending on temperature, by a few seconds a week. So the computers regularly ask for the time over the network, and correct themselves. This is called NTP, and in a data centre the differences are usually below a few milliseconds.

Usually. And corrections can also mean **the clock being set back**.

:::slides
title: How the newer change disappears
nodes:
  m: user 0,0 Mia
  a: server 4.8,0 Server A | fast clock
  b: server 4.8,3 Server B | correct
  d: db 10.6,1.5 Database | latest wins
frames:
  - title: "Mia saves \"Draft\""
    text: "It lands on server A. The true time is 10:00:00.000, but A thinks it's 10:00:00.300."
    links: ["m ~> a: Draft", "a ~> d: Draft, .300"]
  - title: "A moment later she saves \"Final\""
    text: "This time she gets to B. The true time is 10:00:00.200, and B knows it."
    links: ["m ~> b: Final", "b ~> d: Final, .200"]
  - title: "The database compares"
    text: "300 is greater than 200, so \"Draft\" is considered newer. \"Final\" is discarded. **No error, no warning.** Mia got a confirmation."
    links: ["d -> m"]
    hot: [d]
:::

This rule is called *last write wins*, and it's the default in some distributed databases. It's fine for things whose loss nobody would notice. For everything else, it's a silent shredder.

:::quiz
questions:
  - q: "You measure how long a request takes: end time minus start time, both from the ordinary clock. One day it says −4 ms. Why?"
    options: ["A bug in the subtraction", "The request was very fast", "The clock was set back a little in between", "Time travel"]
    answer: 3
    why: "For durations there's a second clock that only ever runs forwards, `time.monotonic()` in Python and `System.nanoTime()` in Java. It doesn't know what time it is, but it can measure."
:::

## What do you really want to know?

Usually you don't need the time at all. You want to know: **could one thing have influenced the other?**

If Ben replies to Mia's message, the reply came afterwards. That's certain, without any clock, because he must have read it. The message is a *cause* of the reply. And if two people on different continents write at the same moment without knowing of each other, there's no "first". They're **concurrent**.

This is what Leslie Lamport thought in 1978. His clock counts no seconds. It has three rules:

1. For every event of my own, I count one up.
2. With every message, I send my count along.
3. When I receive one, I take the greater of the two counts, plus one.

:::slides
title: Lamport's clock with three computers
nodes:
  a: server 0,0 A
  b: server 0,1.6 B
  c: server 0,3.2 C
  x: doc 6.4,1.6 Order
frames:
  - title: "A does something"
    text: A's counter goes to 1. B and C know nothing about it and are at 0.
    links: ["a -> x: A1"]
  - title: "A writes to B"
    text: "A counts to 2 and sends \"2\" along. B was at 0, takes the greater and adds one, so 3."
    links: ["a ~> b: 2", "b -> x: B3"]
  - title: "B writes to C"
    text: "B counts to 4. C had already done something itself and was at 1. It jumps to 5."
    links: ["b ~> c: 4", "c -> x: C5"]
  - title: "The result"
    text: "Along the chain, the numbers rise: 2, 3, 4, 5. Whoever was the cause always has the smaller number. No real clock was needed."
    links: ["a -> b", "b -> c"]
:::

There's one catch. The smaller number doesn't prove the opposite. If C did something at 1 and A is at 2, C wasn't necessarily first. Perhaps they simply know nothing of each other.

If you need to distinguish *that*, each has to keep a separate counter for everybody: "A: 2, B: 3, C: 1". This is called a **vector clock**. If one is greater than or equal to the other in every position, it came later. If some are greater and others smaller, the two are concurrent, and there's a genuine conflict.

:::sort
prompt: "Compare the vector clocks (A, B, C). What's the relationship?"
buckets: [First before second, Concurrent]
items:
  - {text: "(1, 0, 0) and (2, 1, 0)", into: First before second, why: "Every position is at least as large."}
  - {text: "(2, 0, 0) and (0, 1, 0)", into: Concurrent, why: "A is ahead in one and B in the other. Nobody knew of the other."}
  - {text: "(3, 2, 1) and (3, 2, 4)", into: First before second, why: "Two the same, one larger."}
  - {text: "(1, 5, 2) and (2, 4, 2)", into: Concurrent, why: "One larger, one smaller. A genuine conflict that somebody has to resolve."}
:::

## What people really use

:::compare
title: Four ways of creating order
tabs:
  - label: One counts
    text: |
      All changes go through one place that numbers them, such as a primary database or a partition in Kafka.

      **Simple and right.** Always the first choice if it's feasible.
  - label: Version number
    text: |
      "I'm changing version 7." If it's no longer at 7, someone was quicker.

      No clock, no conflict unnoticed. For a single object, that's all you need.
  - label: Hybrid clock
    text: |
      Real time plus a small counter in the Lamport style.

      Resembles a normal time, and still never violates cause and effect. CockroachDB and others use it.
  - label: Honest uncertainty
    text: |
      Google's TrueTime says: "It's between .198 and .203." Spanner then **waits** until that has definitely passed.

      Right across the globe, at the price of special clocks and a few milliseconds.
:::

:::note
kind: tip
title: May I use timestamps at all, then?
text: "Of course. For display (\"3 minutes ago\"), for logs, for deleting after 30 days, for approximate sorting. A few milliseconds don't matter there. The rule is only: **no decision about right and wrong** may depend on whether two timestamps from different machines have been compared."
:::

:::cards
title: What will go wrong here?
items:
  - {front: "A lock is valid for 10 seconds. The holder checks its own clock.", back: "If the program stops for 15 seconds, for example for garbage collection, it carries on as though nothing had happened, and somebody else already has the lock. There's a lesson on this about locks and leases."}
  - {front: "\"Fetch everything that was changed after the last timestamp.\"", back: "A transaction that started earlier but finished later is missed. Overlap a little and recognise duplicates."}
  - {front: "Daylight saving time: a job runs daily at 2:30.", back: "On one day this time occurs twice, and on another not at all. Calculate in UTC."}
:::

:::think
prompt: |
  A notes app works offline on a phone and a laptop. Mia changes the same note on both, on a train without a network. In the evening both synchronise. The app takes the version with the later timestamp. What could go wrong, and what would be better?
answer: |
  Two things go wrong. The clocks of the phone and the laptop may differ, so that the earlier version wins. But even with perfect clocks, something would be lost: Mia had added a paragraph on the phone **and** corrected a date on the laptop. Neither is newer in the sense of "contains the other". They're concurrent, and one is thrown away.

  The app should first *recognise* it. If each version records which one it's based on, it's clear in the evening that both start from version 7. So there's a conflict, whatever the clocks say.

  Then resolve it. The simplest honest solution is to keep both, "Note (conflict from the laptop)", and Mia decides. Better is to merge: different paragraphs can simply be combined. And if you want that to work always and automatically, you need data structures designed for it. They're called CRDTs, and they're the next lesson.
:::
