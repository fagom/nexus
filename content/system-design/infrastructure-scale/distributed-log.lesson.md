---
title: Building the log yourself
level: staff
minutes: 16
summary: You've used Kafka. Now open it up. Underneath there's a surprisingly simple thing, a file that's only ever written at the end, and a few very clever decisions around it.
outcomes:
  - Explain why a log on ordinary disks is so fast
  - Say when a message counts as safe
  - Weigh up the choice between losing data and standing still
key_points:
  - Appending and reading in order are what disks do best.
  - A message is safe when all the copies that are keeping up have it.
  - The log remembers nothing about the readers. Each reader remembers its own place.
  - Older parts go to cheap object storage. Newer designs put everything there straight away.
references:
  - {kind: docs, title: Kafka design, url: "https://kafka.apache.org/42/design/design/", source: Apache Kafka, minutes: 40, why: "The makers explain every decision. One of the best design documents that is publicly available."}
  - {kind: article, title: "Benchmarking Apache Kafka: 2 million writes per second on three cheap machines", url: "https://engineering.linkedin.com/kafka/benchmarking-apache-kafka-2-million-writes-second-three-cheap-machines", source: LinkedIn, minutes: 15, why: "An old measurement that impressively shows what sequential writing achieves."}
  - {kind: article, title: "Kafka is dead, long live Kafka", url: "https://www.warpstream.com/blog/kafka-is-dead-long-live-kafka", source: WarpStream, minutes: 12, why: "The provocative counter-design without disks. Written by a provider, so read it critically."}
interview:
  - q: All the in-sync replicas are down. What do you do?
    level: staff
    a: There are two possibilities, and both hurt. I wait until one of them comes back, and until then nobody can write or read this partition. Or I let a copy that was behind take over. Then things go on immediately, but messages that had already been confirmed are lost. For payments I wait, and for click data I carry on. That's a setting per topic, and it has to be decided beforehand. The default should be to wait.
  - q: Why can adding partitions break consumers?
    level: staff
    a: Because the key is assigned to a partition by hash modulo the number. If I go from 12 to 16, new messages for customer 7 land in a different partition than the old ones. Then two different consumers may be processing the same customer at once, and the order is lost. That's why you choose generously at the beginning. If it has to be changed, I create a new topic, let the old one be read to its end, and only then switch over.
---
A ship's log. Every entry goes at the bottom, with a number and a time. Nobody tears out pages, nobody rubs anything out. Whoever wants to know what happened reads from the place where they last stopped.

This is one of the oldest data structures there are, and one of the most powerful. Databases have one inside them. Kafka is, at its core, **nothing else**. Let's build one.

## A file

Take a file. Write each message at the end. Its number is its position: 0, 1, 2 …

That's it. Really. And it's **fast**, for a reason that surprises many: disks are only slow when they have to jump about. If you write in one go, or read straight on, even an old hard disk manages over 100 MB a second, and an SSD several gigabytes.

:::cards
title: Four small tricks that make it even faster
items:
  - {front: "Not one at a time", back: "Collect messages for a few milliseconds and write them together. A thousand in one go cost hardly more than one."}
  - {front: "No cache of your own", back: "The operating system already keeps freshly read and written files in free memory. Those who read the latest nearly always read from memory."}
  - {front: "Don't unpack", back: "The producer compresses, the log stores it as it is, and the consumer unpacks. The server never looks inside."}
  - {front: "Don't copy", back: "The operating system can send a file straight to the network, without the program touching the bytes. It's called *zero copy*."}
:::

The file gets too large, of course. So cut it up into **segments** of, say, 1 GB. Deleting the oldest is then simply deleting a file. And a small index says at which point in the file number 4,711 is roughly located.

## Many files

One file on one machine has its limits. So a topic is divided into **partitions**, each of them a log of its own on some machine.

The price is known: **order exists only within a partition.** If all messages for customer 7 have the key "7", they go into the same one, and for them everything is in order.

:::quiz
questions:
  - q: "A topic has 12 partitions. A consumer group has 20 processes. How many are working?"
    options: ["20", "1", "240", "12, and 8 are sitting there idle"]
    answer: 4
    why: "One partition belongs to one process in the group, otherwise the order would be lost. So the number of partitions is also the upper limit for parallel working."
:::

## Three copies

If the machine breaks, the log is gone. So each partition gets a leader and two followers, which copy it continuously.

:::slides
title: When is a message safe?
nodes:
  p: server 0,1.5 Producer
  l: db 5,1.5 Leader | up to 57
  a: db 10.6,0 Follower A | up to 57
  b: db 10.6,3 Follower B | up to 57
frames:
  - title: "Append"
    text: Message 58 arrives at the leader. It's in one place. Not yet safe.
    links: ["p ~> l: 58"]
  - title: "Copy"
    text: The followers fetch it, just as a normal consumer would.
    links: ["l ~> a: 58", "l ~> b: 58"]
  - title: "Confirmed"
    text: All three have it. Only now does the leader say "ok", and only now do consumers get to see it.
    links: ["a -> l", "b -> l", "l ~> p: ok"]
  - title: "B falls behind"
    text: B hangs. After a few seconds, it's removed from the group of those **keeping up**. From now on, leader and A are enough, and things go on.
    links: ["l ~> a: 59", "l ..> b", "l -> p: ok"]
    hot: [b]
  - title: "The leader dies"
    text: A becomes the leader, because it's been keeping up and has everything that was confirmed. B may not, since it's missing 59.
    links: ["p ~> a: 60"]
    hot: [l]
:::

This group is called **in-sync replicas**. It's a different way from the majority in Raft: here *all* those keeping up must have it, but the group may shrink. The advantage is that with three copies you can survive two failures, instead of one.

And the danger: if the group shrinks to **one**, "all have it" means "one has it". So set a minimum of 2. Then writing is refused rather than relying on a single machine.

:::sort
prompt: All three are down. A straggler comes back first. Wait, or carry on with gaps?
buckets: [Wait, Carry on]
items:
  - {text: "Payments", into: Wait, why: "An hour's standstill is better than lost, already confirmed payments."}
  - {text: "Mouse movements for statistics", into: Carry on, why: "A few thousand missing don't matter to anybody."}
  - {text: "The source from which other databases are fed", into: Wait, why: "A gap here means wrong copies everywhere, and nobody notices."}
:::

## Who's read what?

Old message systems tick off each message for each receiver. That's expensive. The log does it the other way round: it **remembers nothing**. Each reader knows "I'm at 4,711" and stores this number itself (in another log, by the way).

That's why a new reader costs hardly anything. And that's why you can say "again from yesterday, please". The number is reset, that's all.

:::compare
title: And twice?
tabs:
  - label: Twice in
    text: |
      The producer doesn't get an "ok" and sends again.

      So each producer numbers its messages. The leader sees "I've already got number 12 from you" and ignores it.
  - label: Several topics
    text: |
      "Read from A, write to B and C, move the bookmark", all or nothing.

      There are transactions for that. They work as long as you stay **within** the log.
  - label: Out into the world
    text: |
      Send an email, charge a card, write to a different database.

      The log can't help here. You need an idempotency key, as always.
:::

## Where to put the old ones?

Keeping a year's worth of data on fast disks, three times over, is expensive. So the older segments move into **object storage**, at a fraction of the cost. A reader doesn't notice anything, except that old things take a little longer. This is called *tiered storage*, and has been standard for a few years.

Newer designs go further: no disks any more, everything straight into object storage. Then there's nothing to copy, because the store does that itself, and brokers can come and go. The price is that writing takes a few hundred milliseconds instead of a few. For logs and analytics that's an excellent deal. For something a user's waiting for, it isn't.

:::note
kind: insight
title: The log as the heart
text: "If all changes are in a log, everything else can be rebuilt from it: the search index, the cache, the data warehouse. That's the idea behind change data capture and event sourcing. A table is then only a **snapshot** of what's in the log. Once you've seen it, you see it everywhere."
:::

:::think
prompt: |
  A team wants to keep messages in Kafka "for ever", so that new services can read everything from the beginning. 2 TB arrive daily. What do you say?
answer: |
  The idea behind it is good, but let's do the sums. 2 TB × 365 are 730 TB a year. Three copies on fast disks are over 2 petabytes, just for the first year. In object storage, it's still 730 TB, but with around a tenth to a fifth of the cost per terabyte and without triple storage. So if at all, then with tiered storage.

  Next question: how long would a new service need to read everything? At 500 MB a second, a year takes 17 days. After five years it's three months. "From the beginning" quickly becomes theory.

  And does it need *everything*? Often a service only wants the **current state** for each customer. For this there's compaction: for each key, only the last message is kept. 730 TB become perhaps 200 GB, and the new service is ready in minutes. For real analyses of the history, files in a column format in object storage are better than a log anyway, because you can search selectively there.

  And finally the point that everybody forgets: in five years there'll be messages in formats that no program understands any more, and with personal data that should have been deleted long ago. "For ever" needs a plan for versions and for deletion. Without one, the honest period is 30 days.
:::
