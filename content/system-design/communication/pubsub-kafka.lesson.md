---
title: Events and Kafka
level: intermediate
minutes: 16
summary: A diary that many can read, each at their own pace, and even from the beginning again. Why that's something different from a queue.
outcomes:
  - Tell a log from a queue
  - Choose a key so that order is kept and the load is spread
  - Explain why Kafka is fast and when it's too much
key_points:
  - In a queue, a message is gone after reading. In a log it stays, and each reader has their own bookmark.
  - Order exists only within a partition. The key decides what stays together.
  - More readers than partitions are of no use.
  - An event says what happened. It doesn't tell anybody what to do.
references:
  - {kind: docs, title: Introduction to Apache Kafka, url: "https://kafka.apache.org/42/getting-started/introduction/", source: Apache Kafka, minutes: 10, why: "The terms from the source, brief and clear."}
  - {kind: video, title: "What's an Event Driven System?", url: "https://www.youtube.com/watch?v=rJHTK2TfZ1I", source: Gaurav Sen, minutes: 14, why: "Weighs up what you gain and lose if services only communicate through events."}
  - {kind: article, title: Reliable microservices data exchange with the outbox pattern, url: "https://debezium.io/blog/2019/02/19/reliable-microservices-data-exchange-with-the-outbox-pattern/", source: Debezium, minutes: 20, why: "How events get safely from a database into Kafka. Prepares you for the lesson on sagas."}
interview:
  - q: When Kafka, when a simple queue?
    level: intermediate
    a: A queue if there are tasks that one worker is to do, and which are then finished. Kafka if several independent systems are interested in the same events, if order per customer or order matters, if I want to be able to process again later, or if the volume is very large. Kafka brings more to operate and to understand. For "send an email in the background", it's too much.
  - q: A consumer group has 12 members and the topic has 8 partitions. What happens?
    level: intermediate
    a: Eight members get one partition each and four are idle, because within a group a partition is read by exactly one. That's how the order is kept. To work faster, I'd need more partitions, or each member processes several messages in parallel internally and then has to take care of the order itself. Adding partitions later changes which key goes where, so it's better to start with some reserve.
---
In a queue, you take a note out of the tray, do what it says and throw it away. It was meant for you.

Now imagine a **ship's log** instead. "14:02, order 7 placed. 14:03, order 7 paid. 14:05, order 8 placed." Nobody tears out a page. The accounts department reads it, so does the warehouse, and so do the statistics people. Each has their own bookmark. And if a new colleague joins next year, they can start on **page 1**.

That's the idea behind Apache Kafka. It's so simple that you easily overlook how much it changes.

## Notes or diary?

:::compare
title: Two tools with different jobs
tabs:
  - label: Queue
    text: |
      A message is a **task**: "Send this email."

      One worker does it. Then it's gone.
  - label: Log
    text: |
      A message is an **event**: "Order 7 was paid."

      Anyone who's interested reads along. It stays for a week, a year or for ever.
:::

It's a difference in responsibility too. With a task, the sender knows who's to do what. With an event, they only say **what has happened**. What others make of it isn't their business. A new reader can join without anyone changing the shop.

:::quiz
questions:
  - q: "A bug in the statistics has miscounted for three days. What does a log allow you to do?"
    options: ["Nothing, the messages have been read", "Correct the bug, set the bookmark back by three days and count again", "Ask the shop to send everything again", "Delete the messages"]
    answer: 2
    why: "Reading doesn't change anything in the log. As long as the events are kept, you can process them again as often as you like."
  - q: "What's a good event?"
    options: ["SendWarehouseEmail", "UpdateStatisticsNow", "OrderPaid", "DoStep3"]
    answer: 3
    why: "It states something that has happened, in the past tense. The others are orders to a particular receiver, and belong in a queue."
:::

## Several books, one key

A single book would become too slow at some point. So a **topic** is divided into several **partitions**, each a log of its own on some machine. Which one an event goes into is decided by its **key**.

And now comes the most important sentence about Kafka:

> Order is guaranteed only **within one partition**.

:::slides
title: What the key does
nodes:
  s: server 0,1.5 Shop
  a: stream 5.2,0 Partition 0
  b: stream 5.2,3 Partition 1
  x: worker 10.8,0 Reader 1
  y: worker 10.8,3 Reader 2
frames:
  - title: "Without a key: anywhere"
    text: "\"Order 7 placed\" lands on the left, \"order 7 cancelled\" on the right. Reader 2 happens to be faster and sees the cancellation first."
    links: ["s ~> a: 7 placed", "s ~> b: 7 cancelled"]
    hot: [b]
  - title: "Key: order number"
    text: Everything about order 7 goes into the same partition, in the right order. Order 8 may be somewhere else, because the two have nothing to do with each other.
    links: ["s ~> a: 7, 7, 7", "s ~> b: 8, 8"]
  - title: "One reader each"
    text: In a group, each partition belongs to exactly one reader. So two readers are twice as fast, and the order is kept.
    links: ["a ~> x", "b ~> y"]
  - title: "A reader fails"
    text: Its partition goes to another one, which carries on from the last bookmark saved. Some things may be processed twice because of that.
    links: ["a ~> y", "b ~> y"]
    hot: [x]
:::

The key is thus a decision as with sharding. The order number spreads things well. The country as a key would put half of all events into one partition.

:::sort
prompt: Which key fits?
buckets: [Good key, Bad key]
items:
  - {text: "Account number for bank transactions", into: Good key, why: "Order counts per account, and there are many accounts."}
  - {text: "The date", into: Bad key, why: "Everything from today goes into one partition, and the others are idle."}
  - {text: "Vehicle ID for positions", into: Good key, why: "Each vehicle's track stays in order."}
  - {text: "\"paid\" or \"unpaid\"", into: Bad key, why: "Two values, so at most two partitions are used. And the events of one order are torn apart."}
:::

## The bookmark

Each group notes how far it has read, the **offset**. If it saves this *before* working, an event can be lost in a crash. If it saves it *afterwards*, one can come twice. You know this from the last lesson, and the answer is the same: afterwards, and make repetition harmless.

The most important figure is therefore the **lag**: how far is a group behind the end of the log? If it grows, the readers can't keep up. If it exceeds the retention time, events disappear **before** they've been read.

## Why is it so fast?

Kafka does something that seems naive: it writes everything to the disk. The trick is that it does so only **in order**.

:::cards
title: Four simple reasons
items:
  - {front: "Only ever add to the end", back: "Disks are very fast when they don't have to jump. You know it from the log of a database."}
  - {front: "In batches", back: "Many small messages travel as one large package. That saves greetings and compresses well."}
  - {front: "The operating system's memory", back: "Fresh data is still in memory when the readers fetch it. The disk isn't involved in reading at all."}
  - {front: "Pass it through", back: "Data goes from the file straight to the network without the program copying it. It's called zero copy, and works only if no conversion or encryption gets in the way."}
:::

And safety? Each partition has copies on other machines, usually three altogether. With the setting `acks=all`, the sender waits until all the copies that are keeping up have it. Combine it with a minimum of two, or "all" may mean just one.

## What it costs

Kafka is a tool for a lot of data and a lot of readers. If you have one sender, one receiver and a hundred messages a minute, a table in Postgres is enough.

:::note
kind: warning
title: Events are an API
text: "As soon as other teams read your events, the same applies as with a socket in the wall: you may no longer change them at will. Write down the format, check it automatically before sending, and only add fields. A renamed field in an event breaks programs of which you don't even know that they exist."
:::

There's something else that's often underestimated. If five services react to events, **there's no place any more where you can read what happens after an order**. Everything's loosely connected, and hard to follow. For a process with fixed steps, somebody who conducts it is often clearer. More on that in the lesson on sagas.

:::video
youtube_id: UNUz1-msbOM
title: "System Design: Why is Kafka fast?"
channel: ByteByteGo
minutes: 5
why: "The points about disks and copying, drawn very clearly."
:::

:::think
prompt: |
  A parcel service publishes the position of every parcel with the parcel number as the key. 8 partitions. In December, the volume doubles, and the group "customer notifications" is falling further and further behind, although 16 readers are running. Why don't they help, and what are the options?
answer: |
  With 8 partitions, at most 8 readers can work. The other 8 are idle. Restarting or adding more changes nothing.

  First look at what a reader spends its time on. If it calls an email service for each message and waits 200 ms, it manages five a second, although the processor is asleep. Then it can handle many at once internally, for example 50 at a time with different parcel numbers, as long as events of the *same* parcel stay in order. That's often a factor of ten without touching Kafka.

  Second, increase the partitions, to 32, say. From then on, parcel numbers are distributed differently. For a short time, old events of a parcel may be in one partition and new ones in another, so the order can get mixed up for parcels in transit. So plan it for a quiet moment, and choose more than necessary right away.

  And third, does a customer need a message for *every* position? If only the change to "out for delivery" counts, filter out the rest beforehand. That's probably 90% of the volume.
:::
