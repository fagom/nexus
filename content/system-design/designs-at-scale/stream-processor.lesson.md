---
title: "Design: a stream processor with exactly-once results"
level: staff
minutes: 30
summary: "Ten million events a second, sums that have to be right to the cent, and computers that die in the middle of it. What “exactly once” really means, how Flink does it, and at which point it breaks all the same."
outcomes:
  - Say precisely what exactly-once promises and what it doesn't
  - Follow a checkpoint through a running system
  - Calculate how long a job needs to catch up after an outage
  - Handle late events, uneven keys and changes to a running job
key_points:
  - "Nobody processes everything exactly once. The effect should be visible exactly once."
  - A checkpoint is a photo of all the states and positions that belong together.
  - Input, state and output have to agree on the same moment. The weakest of the three decides.
  - The time for catching up is the outage divided by the reserve. Without a reserve, never.
  - Event time and arrival time are two things. Whoever confuses them gets different sums each time.
references:
  - {kind: article, title: An Overview of End-to-End Exactly-Once Processing in Apache Flink, url: "https://flink.apache.org/2018/02/28/an-overview-of-end-to-end-exactly-once-processing-in-apache-flink-with-apache-kafka-too/", source: Apache Flink, minutes: 12, why: "The clearest explanation of how checkpoints and output work together."}
  - {kind: paper, title: Disaggregated State Management in Apache Flink 2.0, url: "https://www.vldb.org/pvldb/vol18/p4846-mei.pdf", source: VLDB 2025, why: "What changes if the state no longer lives on the workers."}
  - {kind: docs, title: "KIP-939: Support Participation in 2PC", url: "https://cwiki.apache.org/confluence/display/KAFKA/KIP-939%3A+Support+Participation+in+2PC", source: Apache Kafka, why: "Describes the gap that the bad day of this lesson falls into, and how it's to be closed."}
  - {kind: video, title: "Exactly-Once Semantics Revisited: Distributed Transactions across Flink and Kafka", url: "https://www.youtube.com/watch?v=wyGLz8CPdRQ", source: Confluent, minutes: 31, why: "The same gap, explained step by step by somebody who's working on it."}
interview:
  - q: What does exactly-once mean?
    level: staff
    a: That the result looks as if every event had been counted exactly once, even if parts were calculated again after a crash. The processing itself does get repeated. Internally this works because state and input positions are saved together, so after a crash both go back to the same moment. For the outside world, it needs either a transaction that's only made visible with the checkpoint, or an output in which repeating does no harm, such as overwriting by a key. An email that's already been sent can't be taken back by either.
  - q: Your job was down for ten minutes. When is it up to date again?
    level: staff
    a: That depends on the reserve. If it can process 25 percent more than what's coming in, it needs ten divided by 0.25, so 40 minutes. In addition, there's the time for loading the state and the part since the last checkpoint which is calculated twice. That's why I'd plan the reserve from the promise, for example "up to date again within half an hour", and not from the average load. And if sources send in lockstep, I make sure that one that's ahead waits for the others, otherwise the state swells while catching up.
  - q: How do you change a job that's been running for a year with 5 TB of state?
    level: staff
    a: I take a savepoint, start the new version from it beside the old one, and have it write to a separate output. Then I compare the two for a day. If the results agree, I switch the readers over, and stop the old one later. For this to work, each state has a stable name and a format that can be extended. If the logic changes so much that the old state is no longer usable, I build it up again from the stored history, and for that the history has to be kept for long enough.
---
You're counting the people who enter a stadium. In your hand you've got a clicker, and at some point somebody bumps into you and it falls on the ground. It reads 0.

You wrote down on a piece of paper ten minutes ago: *"14,200."* Good. But how many have come in **since then**? If you'd noted next to it "up to ticket number 88,417", you could go through the tickets again from that point on.

You've just invented the checkpoint. The number **and** the position, noted at the same moment. One without the other is worthless.

Now the same with ten million people a second, 500 entrances, and money for each. Ten minutes for you: what do you write down, when, and who does it?

## 1. What are we building?

A platform on which teams run calculations over never-ending streams: revenue per restaurant in the last hour, suspicious patterns, prices according to demand.

- **10 million events a second** in total, 1 KB each
- **2,000 jobs** from many teams
- The largest has **10 TB of state** (a small memory for each of 200 million customers)
- Results after a few seconds
- For money, the sums have to be **right**, even after a crash

We leave out the log in which the events are (Kafka or similar, and it has its own lesson), and the query language.

The question you should ask: **"What happens to the results?"** If they go into a chart, a duplicate is no big deal. If they go onto an invoice, it is. That decides on half of the effort.

## 2. The calculation

10 million × 1 KB = **10 GB a second**. One processor core manages perhaps 50,000 simple events a second. That's 200 cores. For real jobs with state, assume four times that. A few dozen large machines. So the quantity isn't the problem.

The **state** is. 10 TB on 200 workers are 50 GB each. If one dies, a new one has to fetch its 50 GB: at 250 MB/s, more than three minutes. In most designs, the **whole job** stops during that time, since the parts depend on one another.

And then comes the part that's nearly always forgotten. During the outage, events kept arriving.

> time to catch up = outage ÷ reserve

:::bars
title: Ten minutes of outage. When is it up to date again?
unit: " min"
caption: "Reserve means how much more the job can handle than what's coming in. Own calculation."
items:
  - {label: "10 percent reserve", value: 100}
  - {label: "25 percent reserve", value: 40}
  - {label: "50 percent reserve", value: 20}
  - {label: "100 percent reserve", value: 10}
:::

:::note
kind: insight
title: Good utilisation is a trap
text: |
  A job running at 95 percent looks efficient. After ten minutes of outage, it needs more than three hours to be up to date. At 100 percent it never manages it. In stream processing, the reserve isn't waste but **the speed at which you recover**.
:::

## 3. The simple design

:::slides
title: A job is a chain of workers
nodes:
  k: stream 0,1.6 Event log | numbered
  a: worker 4.8,0 Read
  b: worker 4.8,3.2 Read
  c: worker 10,0 Sum | A to M
  d: worker 10,3.2 Sum | N to Z
  o: db 15,1.6 Results
frames:
  - title: Divided input
    text: "The log's divided into partitions, and each event has a number. Each reader knows exactly how far it's got."
    links: ["k ~> a", "k ~> b"]
    hot: [k]
  - title: Sort by key
    text: "All the events of one restaurant have to go to the same worker. That's the only way it can add up without asking anybody."
    links: ["a ~> c", "a ~> d", "b ~> c", "b ~> d"]
    hot: [c, d]
  - title: State right beside it
    text: "The current sum is in local memory or on the local disk. There's no database call per event, otherwise 10 million a second would be impossible."
    links: ["a -> c", "b -> d"]
    hot: [c, d]
  - title: Results outwards
    text: "At the end of each window, the sum goes out. And exactly here, at the edge, it gets difficult."
    links: ["c ~> o", "d ~> o"]
    hot: [o]
:::

## 4. Deep dive 1: a photo of a moving train

The job's running. We want to save **all** the states, in such a way that they fit together. Stopping everything would be simple, but ten million a second are coming in.

The trick is a **marker** in the stream. It's sent along with the events, like a red sheet of paper in a stack.

:::slides
title: A checkpoint passes through
nodes:
  j: service 0,0 Coordinator
  k: stream 0,3.2 Event log
  a: worker 5,3.2 Reader
  c: worker 10,3.2 Sum
  s: blob 7.6,0 Storage
  o: stream 15,3.2 Output
frames:
  - title: The marker sets off
    text: "“Checkpoint 42.” The reader notes its position, for example event 88,417, and passes the marker on."
    links: ["j ~> a: 42", "k ~> a"]
    hot: [a]
  - title: It overtakes nobody
    text: "The marker stays in line. Everything ahead of it belongs to photo 42, and everything behind it to 43."
    links: ["a ~> c: marker 42"]
    hot: [c]
  - title: Save the state
    text: "If the marker has arrived from **all** the inputs, the worker saves its state. In the background, and only what's changed."
    links: ["a ~> s", "c ~> s"]
    hot: [s]
  - title: Prepare the output
    text: "The results since 41 are written, but not visible yet. They're waiting for confirmation."
    links: ["c ~> o: prepared"]
    hot: [o]
  - title: Everyone's reported in
    text: "Only now is 42 valid. The coordinator says so, and the output becomes visible. If anything dies beforehand, everything goes back to 41."
    links: ["c ~> o: visible"]
    hot: [j, o]
:::

After a crash: load state 41, set the reader back to position 41, carry on. A few seconds are calculated **twice**. You can't see it in the result, because the state doesn't know about the first attempt any more.

What if one input's slow, and its marker doesn't arrive? Then the others wait, and the checkpoint takes ages. This happens **precisely when there's a lot going on**. The way out: the marker may jump the queue, and the events it overtook are saved with the photo. The photo gets larger, but it gets finished.

## 5. Deep dive 2: the edge of the world

Inside, everything's fine. But the result has to go out. Three ways:

:::compare
title: How does the result get out exactly once?
tabs:
  - label: Overwrite
    text: |
      "Revenue for restaurant 7, 14:00 to 15:00: 812.40". Write this under a **fixed key**. If it comes twice, it's still the same thing.

      The simplest and most robust option. Always check first whether it's possible.
  - label: Transaction
    text: |
      Everything since the last checkpoint is in an open transaction. It's only completed when the checkpoint's valid.

      Works for lists to which things are added. The price: results only become visible **every checkpoint**. One minute's interval means a minute's delay.
  - label: Not at all
    text: |
      An email, a payment through someone else's service, a warning signal. What's gone is gone.

      So give the receiver an **ID** by which they can recognise repetitions, and accept that you're relying on them.
:::

:::sort
prompt: How do you make the output repeatable?
buckets: [Overwrite by key, Transaction, ID for the receiver]
items:
  - {text: "Current revenue per restaurant in a database", into: Overwrite by key, why: "Writing the same sum twice changes nothing."}
  - {text: "A stream of corrected bookings for other jobs", into: Transaction, why: "The list only grows. A duplicate would be a second booking."}
  - {text: "Triggering a payout with a payment provider", into: ID for the receiver, why: "The provider has to recognise the second attempt. You can't undo it."}
  - {text: "Number of active drivers on a map", into: Overwrite by key, why: "The latest value replaces the old one. You needn't even be exact here."}
:::

## 6. Deep dive 3: what time is it, actually?

A driver goes into a tunnel. Their phone notes a trip at 14:58, and sends it at 15:07. Which hour does it belong to?

If you go by the **arrival**, it's in the wrong hour. And worse: if you calculate the day again tomorrow, something different comes out. So go by the **event time**.

But then, when is the hour from 14:00 to 15:00 finished? You need a statement such as: *"I think that everything up to 14:55 has arrived."* That's the **watermark**. It's a guess, and you decide how cautious it is:

- Wait for 10 seconds: quick, and a lot is missing.
- Wait for 10 minutes: nearly complete, and always ten minutes late.
- **Both:** a preliminary result straight away, and a corrected one later. This is only possible if the output can overwrite.

And what comes after that still? Not silently away. Into a separate stream, counted, with an alarm if it becomes more than usual.

A nasty special case: one partition receives **no** events any more. Its watermark stands still, and the whole job is waiting for it. All other results stop, although everything seems healthy. So sources without traffic have to be declared idle after a while.

:::quiz
questions:
  - q: "A job works at 80 percent of its capacity (25 percent reserve) and was down for 12 minutes. How long does it take to catch up?"
    options: ["12 minutes", "48 minutes", "3 minutes", "It never catches up"]
    answer: 2
    why: "12 divided by 0.25 is 48. While it's catching up, new events keep arriving."
  - q: "All results of a job have stopped. No errors, no load. One input partition has been empty for an hour. What's the reason?"
    options: ["The disk is full", "The checkpoint's too large", "The job is finished", "The watermark of the empty partition isn't advancing, so no window closes"]
    answer: 4
    why: "The slowest watermark counts. Mark silent sources as idle, so that nobody waits for them."
:::

## 7. Deep dive 4: ten terabytes that have to move

Three minutes of loading for each crash. With 200 workers, something breaks every few weeks, and each new version is a deliberate "crash". What helps?

**Only save changes.** The state consists of files that never change (as with modern databases). A checkpoint uploads only the new ones.

**Keep a second copy ready.** Another worker keeps the state of the first one up to date. Quick, but twice the disk.

**State no longer lives on the worker at all.** The main copy is in remote storage, and the local disk is only a cache. That's the way Flink 2.0 has taken. A new worker starts at once, and fetches what it needs. The authors report checkpoints up to 94 percent shorter, and recovery up to 49 times faster. The price is that some accesses go over the network. For this, the processing had to be rebuilt so that a worker does other things while it's waiting, without mixing up the order per key.

And the **uneven keys**: one restaurant chain has 30 percent of all the events. Its worker is at 100 percent, the others at 20. More workers don't help. The solution's an intermediate step: first add up in 50 random sub-groups, and then the 50 partial sums. This works for sums, but not for "the median".

## 8. The bad day

This case is put together from what's described in the documentation of Flink and Kafka. It's happened to many teams in a similar form.

A billing job writes with transactions. Checkpoint 42 is complete. All parts have reported "prepared". The coordinator notes: *42 is valid.* And at **this** moment the cluster fails, before the output has been told "make it visible".

No problem, thinks the team. That's exactly what it was built for. After the restart, the confirmation is simply made up for.

The restart takes 40 minutes. But the log has a rule of its own: transactions that have been open for longer than **15 minutes** are presumed dead, and it throws them away. The job comes back, wants to confirm 42, and hears: *don't know that one.*

The state says: *counted.* The output says: *never seen.* A few seconds of revenue are missing, for good, in a system called "exactly once". There's a line in the log about it. Nobody's got an alarm for that.

:::think
prompt: |
  Who's made a mistake here? What would you change immediately, and what in the long run? And how would you have **noticed** the missing seconds?
answer: |
  Strictly speaking, nobody. Two systems have each made a sensible decision, but about the same question. For a prepared transaction, only **one** may decide, and that's the coordinator. The log mustn't give up on its own. That's precisely the change that's described in KIP-939.

  **Immediately:** set the transaction timeout to far more than the longest conceivable outage. Hours, not minutes. The price: readers of the output wait for that long if a transaction really is orphaned. And: alarm if a checkpoint is older than half of the timeout. From then on it's urgent, and everyone should know so.

  **In the long run:** ask whether you need the transaction at all. If each result has a fixed key, writing it again is harmless, and the whole problem disappears. The most robust exactly-once is the one with the fewest participants.

  **Noticing:** a second, independent calculation. Every night, count the raw events of yesterday with a simple batch job, and compare. The number of events in = the number in the results + the number of late ones. For money, that isn't optional. Whoever only trusts their stream finds the error when the first customer calls.
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"There was a bug in the logic for a week. Correct everything.\"", back: "Start the job anew from a week ago, with the corrected logic, into a **new** output. For this, the raw events have to be kept for long enough, for instance as files in object storage. When it's caught up, switch the readers over. If you only keep three days, you can't repair anything that's older."}
  - {front: "\"Results in 10 milliseconds instead of seconds.\"", back: "Then forget transactional output, as it only appears with the checkpoint. Pass on results at once, marked as preliminary, and let the receiver deal with corrections. Buffers in the network have to become small too, and that costs throughput. Ask what the 10 ms are for."}
  - {front: "\"2,000 jobs on one cluster.\"", back: "Each job gets its own small cluster, so a faulty one doesn't take down the others. What they share is the log and the storage. That's where limits per team belong. And most of the 2,000 are tiny: let these run on fractions of a core, otherwise they cost more than the ten large ones."}
  - {front: "\"Traffic at noon is five times that at night.\"", back: "Scaling means redistributing state, which is a short outage. So not every five minutes, but two or three times a day, ahead of the known curve. The state is divided into many small, fixed groups from the beginning. Only whole groups move, and nobody has to recalculate keys."}
  - {front: "\"Join two streams, orders and payments.\"", back: "Each has to wait for the other one, so both are kept in the state. For how long? If you say \"for ever\", it grows without end. So set a deadline, such as 24 hours, and after that send the unmatched ones to a separate output. Those are often the most interesting cases."}
:::

## 10. What does each level sound like?

:::compare
title: "\"Does your system guarantee exactly-once?\""
tabs:
  - label: Senior
    text: |
      "Yes, we use Flink with checkpoints and Kafka transactions."

      Those are the right tools. But what exactly do they guarantee?
  - label: Staff
    text: |
      "Within the job, yes, as state and positions are saved together. Towards the outside, it depends on the destination. In the database we overwrite by key, so repeating is harmless. For the payment provider we send an ID. And the transaction timeout is longer than our longest outage, otherwise there'd be a gap there."

      Knows the boundary, and what's behind it.
  - label: Principal
    text: |
      "I don't promise that to the business. I promise that yesterday's sum is final by 6 o'clock and has been checked against an independent count, and that preliminary figures are marked as such. How we achieve that internally is up to us. Since we've been doing it like this, nobody has argued about streaming guarantees, and we find deviations before finance does."

      Replaces a technical word with a promise that can be checked.
:::

:::quiz
questions:
  - q: "Why isn't it enough to save only the sum in a checkpoint?"
    options: ["Sums are inaccurate", "The sum is too large", "Without the matching input position, nobody knows from where to continue", "It takes too long"]
    answer: 3
    why: "Number and position have to be from the same moment. Otherwise you count events twice or not at all."
  - q: "Which output is the most robust against repetition?"
    options: ["Writing by a fixed key", "Adding to a list", "Sending an email", "Increasing a counter by one"]
    answer: 1
    why: "The same value under the same key can be written as often as you like. It needs no agreement between systems."
  - q: "One key has 30 percent of all events, and its worker's overloaded. What helps?"
    options: ["Twice as many workers", "A larger checkpoint interval", "A longer watermark", "Add up partial sums in random sub-groups first"]
    answer: 4
    why: "The key itself has to be divided. More workers don't get any of its work."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I explain what exactly-once does **not** promise?
- What's saved in a checkpoint, and why together?
- How long does it take to catch up after 10 minutes of outage?
- What happens with an event that's 20 minutes late?
- What happens at the output if the restart takes an hour?
- Who recalculates independently?

:::video
youtube_id: wyGLz8CPdRQ
title: "Exactly-Once Semantics Revisited: Distributed Transactions across Flink and Kafka"
channel: Confluent, an IBM Company
minutes: 31
why: "Shows the gap from the bad day, and the plan for closing it."
:::
