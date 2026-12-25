---
title: "Design: a key-value store"
level: advanced
minutes: 18
summary: Only two commands, `put` and `get`. But on a hundred machines, of which one is always broken. Here all the building blocks from this course come together.
outcomes:
  - Distribute data over many machines and find it again
  - Calculate with N, W and R
  - Explain how copies that have drifted apart find each other again
key_points:
  - Consistent hashing says where a key lives, without asking anybody.
  - With N = 3, W = 2, R = 2, one machine may fail, and you still read what was last written.
  - Three quiet repairmen keep the copies the same, namely on reading, on return and at night.
  - On each machine, writing means appending. Tidying up happens later.
references:
  - {kind: paper, title: "Dynamo: Amazon's highly available key-value store", url: "https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf", source: Amazon, minutes: 50, why: "The model for this lesson. Remarkably readable, and full of honest experience."}
  - {kind: docs, title: Cassandra architecture – Dynamo, url: "https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html", source: Apache Cassandra, minutes: 20, why: "How the ideas look in a system that thousands of companies use today."}
  - {kind: paper, title: "Amazon DynamoDB: a scalable, predictably performant database service", url: "https://www.usenix.org/conference/atc22/presentation/elhemali", source: USENIX ATC 2022, minutes: 40, why: "What Amazon did differently 15 years later, and why. The comparison of the two is the best lesson."}
interview:
  - q: What do N, W and R mean, and what do you choose?
    level: advanced
    a: N is the number of copies, W how many must confirm a write and R how many are asked when reading. If W + R is greater than N, the two groups overlap, so reading meets at least one with the latest state. My default is 3, 2, 2, because one machine can fail without anything stopping. For very frequent reading where a little delay doesn't matter, I take R = 1. It isn't a full guarantee, though. Without additional measures, two simultaneous writes still have to be resolved.
  - q: A node was gone for an hour. How does it catch up?
    level: advanced
    a: In several stages. While it was away, others accepted its writes with a note and hand them over when it's back. Whatever's missing after that is repaired when someone reads the key and the copies differ. And for keys that nobody reads, a background job compares the copies by means of hash trees. This lets two nodes find out with very little data exchange in which area they differ. If it was gone for longer than the tombstones are kept, I fill it from scratch.
---
"Build me something with two commands. `put(key, value)` and `get(key)`."

On one computer, that's a dictionary, an exercise for the first week. Now add: a hundred terabytes, a hundred machines, and one of them is always broken. **And writing must always work.**

It's the task in which everything you've learned comes together. Amazon solved it in 2007 for its shopping basket and wrote it down. Half of today's databases descend from that paper.

## Where does what live?

100 TB don't fit on one machine. So each key needs a home, and everyone must know where it is.

You know the answer from the lesson on consistent hashing. A ring. Each node sits on many places on it, each key is hashed onto a position, and the next node clockwise is responsible. The **two after that** keep the copies.

:::slides
title: Writing with three copies
nodes:
  c: client 0,1.5 Client
  a: server 4.6,1.5 Any node | coordinator
  x: server 9.6,0 Node B
  y: server 9.6,1.6 Node C
  z: server 9.6,3.2 Node D
frames:
  - title: "Ask anybody"
    text: The client talks to any node. It calculates from the ring that basket7 belongs to B, C and D. No central directory.
    links: ["c ~> a: put basket7"]
  - title: "To all three"
    text: It sends the value to all three at the same time.
    links: ["a ~> x", "a ~> y", "a ~> z"]
  - title: "Two are enough"
    text: B and C have confirmed. That's W = 2, so the client gets its "saved". D will follow, and nobody waits for the slowest.
    links: ["x -> a: ok", "y -> a: ok", "a ~> c: saved"]
  - title: "D is broken"
    text: No matter. Two were there. The coordinator leaves a note at a neighbour for D, "to be delivered when it's back".
    links: ["a ~> x", "a ~> y", "a ..> z"]
    hot: [z]
:::

## Three little numbers

- **N** – how many copies there are. Usually 3.
- **W** – how many have to confirm when writing.
- **R** – how many are asked when reading.

If **W + R > N**, there's a beautiful consequence: the group that was written to and the group that's read from **overlap**. At least one of those asked knows the latest value.

:::compare
title: Three settings with N = 3
tabs:
  - label: W2 R2
    text: |
      The all-rounder. 2 + 2 = 4 > 3, so there's an overlap.

      One machine may fail, and reading and writing go on.
  - label: W3 R1
    text: |
      Reads very quickly, and still sees the latest.

      But **a single** broken node, and nobody can write any more.
  - label: W1 R1
    text: |
      As fast as possible and nearly always available.

      But you may read old things: 1 + 1 isn't greater than 3. Fine for logs and counters.
:::

:::quiz
questions:
  - q: "N = 5. You want two machines to be able to fail without reading or writing stopping, and still an overlap. What do you choose?"
    options: ["W 5, R 1", "W 2, R 2", "W 1, R 5", "W 3, R 3"]
    answer: 4
    why: "3 + 3 = 6 > 5, and each needs only three of five. That's the rule of the majority."
  - q: "Does W + R > N guarantee that everybody always sees the same?"
    options: ["Yes, absolutely", "No, it has no effect", "Not in all cases. For example, if two write at the same time, or a write has only reached one node", "Only on Sundays"]
    answer: 3
    why: "It's a strong everyday property, but not linearizability. If you need that, you need consensus, such as Raft."
:::

## Two write at the same time

There's no boss here. Mia puts a book in the basket on her phone and a pair of shoes on her laptop. The two writes reach different nodes at the same time. Which is right?

**Both.** Amazon gave each value a small history, a *vector clock*. If you can tell that neither knew the other, both are kept and returned when reading. The application merges them: book and shoes.

It's correct and laborious. Many successors, such as Cassandra, take the simple way: the later timestamp wins, field by field. You know the danger from the lesson on clocks. And in today's DynamoDB, each group has a leader through which all writes go. Then there's an order, and no conflict at all. **15 years of experience led to accepting a boss after all**, only one that's replaced within seconds.

## Three quiet repairmen

Copies drift apart, all the time. Three helpers bring them back together:

:::cards
title: How copies find each other again
items:
  - {front: "**When it returns** – hinted handoff", back: "While D was away, a neighbour collected its post. When D is back, it gets everything delivered. Good for minutes to hours."}
  - {front: "**When reading** – read repair", back: "Two are asked, and one has something older. The reader gets the newer, and the older one is quickly corrected."}
  - {front: "**At night** – comparing", back: "What nobody reads, nobody notices. So the nodes compare themselves. Not every key, but hashes of hashes, a *Merkle tree*: if the top one's the same, everything's the same. If not, look where they differ."}
:::

The third trick is particularly beautiful. Two nodes with a billion keys can find out with just a few messages *where* they differ, like two people who compare a book by first asking "are all your chapters the same length?".

And deleting? As with CRDTs: leave a **tombstone**. If you simply remove the value, D comes back, still has it, and diligently distributes it again. The dead rises. That's why tombstones are kept for several days, and that's why a node that was away for longer than that must start from scratch.

## Who's still there?

A hundred nodes without a boss. How does everyone know who's alive? **Gossip.** Every second, each tells a random other one what it's heard. After a few rounds everybody knows it, just as in a small village. Nobody has to be in charge of it.

## On a single machine

Now the lowest layer. Changing in the middle of files is slow. So: only ever **append**.

:::order
prompt: How does one node process a write?
items:
  - "Append it to the log, so that it survives a crash"
  - Add it to a sorted table in memory
  - Confirm
  - "When the table's full, write it to disk as a finished, sorted file"
  - "In the background, merge many small files into large ones and throw out old values"
why: "This is called an LSM tree. Writing is extremely fast. When reading, you may have to look in several files, and Bloom filters say in advance in which one it certainly isn't."
:::

:::sort
prompt: Is a store like this the right choice?
buckets: [A good fit, Take something else]
items:
  - {text: "Shopping baskets and sessions, by user", into: A good fit, why: "Always by one key, and always writable."}
  - {text: "\"All customers in Hamburg with open invoices\"", into: Take something else, why: "It only knows keys. That's a question for a relational database."}
  - {text: "Sensor readings by device and time", into: A good fit, why: "A lot of writing, and always by the same key."}
  - {text: "Account balances with transfers", into: Take something else, why: "Two keys that have to change together, and no conflicts permitted."}
:::

:::note
kind: tip
title: In an interview
text: "Don't try to show everything. Get the simple picture right first (ring, three copies, two confirmations), and then ask: \"What would you like to go deeper into? Conflicts, repair or the storage on disk?\" That shows that you have an overview and leaves you time for one topic done properly."
:::

:::think
prompt: |
  A team runs this store with N = 3 across three zones, W = 2, R = 2. A whole zone fails, and everything goes on working. Two hours later, a disk breaks in one of the remaining zones. What's happening now, and what should have been done in those two hours?
answer: |
  After the zone failed, two copies of each key remained, exactly as many as W and R need. Everything worked, but **without any reserve**. If a disk now breaks, there's only one copy left of its keys. For those, neither reading nor writing works, since two are needed. For all others everything continues. And if this last copy goes too, data is really lost.

  What could have been done? The obvious idea is to create the third copy in the two remaining zones. But that means copying a third of all data, in the middle of peak load, and if the zone comes back an hour later, everything was for nothing. That's why systems usually wait a while first. With one node you wait minutes, and with a zone, longer.

  So the honest answer: decide beforehand. Is there enough space and network in two zones to restore three copies? How long do we wait? Who decides? As a stopgap, you can lower to R = 1 for less important data. Then people read, possibly something old, instead of nothing. And that's a decision for each kind of data and not for the whole store. Whoever only considers it during the outage will decide wrongly.
:::
