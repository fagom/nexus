---
title: The class register that everyone reads
level: advanced
minutes: 11
summary: "In the register it says line by line what happened. The class teacher reads it, so does the office, each at their own pace, and nobody erases anything. That's Kafka. What partitions are, why order only applies within them, and what to do with a broken message."
outcomes:
  - Explain topic, partition, consumer group and offset
  - Choose a key for the right order
  - Process safely when messages come twice
  - Deal with broken messages and a backlog
key_points:
  - The log stays. Each group remembers for itself how far it's got.
  - Order only within a partition. The key decides which.
  - No more consumers than partitions.
  - First process, then commit. So duplicates are possible.
  - One broken message mustn't stop the whole queue.
references:
  - {kind: docs, title: "Kafka Documentation: Introduction and Design", url: "https://kafka.apache.org/documentation/", source: Apache Kafka, minutes: 40, why: "Read \"Introduction\" and \"Design\". Surprisingly readable."}
  - {kind: docs, title: "Apache Kafka Support", url: "https://docs.spring.io/spring-boot/reference/messaging/kafka.html", source: Spring Boot, minutes: 10, why: "How sending and receiving look in Spring."}
  - {kind: article, title: "Exactly-once Semantics are Possible: Here's How Kafka Does it", url: "https://www.confluent.io/blog/exactly-once-semantics-are-possible-heres-how-apache-kafka-does-it/", source: Confluent, minutes: 15, why: "What's really behind the promise, and where it ends."}
interview:
  - q: How does Kafka guarantee order?
    level: intermediate
    a: "Only within a partition. Messages with the same key end up in the same partition, and there one consumer of a group reads them one after the other. So I choose as the key whatever has to be in order, for example the order number. If I increase the number of partitions later, the assignment changes, so I plan enough from the start."
  - q: What do you do with a message that always fails?
    level: intermediate
    a: "Distinguish. If the fault's temporary, so the database is down, repeat with a pause, and stop reading, because the next one would fail too. If the message itself is broken, after a few attempts put it in a dead letter topic with the reason, and go on. In addition an alarm on that topic and a way to feed them in again after the repair."
---
In the school there's a **register**. Every morning a line's added: "8:05, Asha present." "8:06, Ravi missing."

The class teacher reads it at noon. The office on Friday. The headmistress when there's trouble. Each has their **own bookmark**. Nobody erases a line because they've read it. And if the office was ill, it simply reads on from where its bookmark is.

That's **Kafka**: a log to which things are only ever added.

The other kind is the **queue** (RabbitMQ, SQS): a pile of tasks. Whoever takes one works on it, and it's gone.

:::compare
title: Log or queue?
tabs:
  - label: Queue
    text: |
      "Create this PDF." One worker does it, done.

      Simple, each task by itself, no order necessary.
  - label: Log
    text: |
      "Order 7 was paid." Whom does that concern? Email, warehouse, statistics, and next year something nobody's thought of yet. All read the same, and new ones can start from the beginning.
:::

## Partitions: several registers

One register, one reader: soon too slow. So the topic's divided, say into 4 **partitions**. Which line goes where is decided by the **key**:

:::slides
title: The key decides
nodes:
  p: service 0,1.6 Shop
  a: stream 5,0 Partition 0
  b: stream 5,1.6 Partition 1
  c: stream 5,3.2 Partition 2
  x: worker 10,0.8 Worker A
  y: worker 10,2.8 Worker B
frames:
  - title: "The same key, the same partition"
    text: "Everything about order 7 goes to partition 1: created, paid, shipped. In this order."
    links: ["p ~> b: order 7"]
    hot: [b]
  - title: "A group shares the partitions"
    text: "Each partition is read by exactly **one** worker in the group. So \"shipped\" never overtakes \"paid\"."
    links: ["p -> a", "p -> b", "p -> c", "a ~> x", "b ~> x", "c ~> y"]
    hot: [x, y]
  - title: "Worker B drops out"
    text: "A takes over its partitions and reads on from B's bookmark. Whatever B had done but not yet noted comes **again**."
    links: ["a ~> x", "b ~> x", "c ~> x"]
    hot: [x]
:::

Between two partitions there's **no** order. Do you need it across everything? Usually only per order, per customer, per account. That's then your key.

```java
int partition(String key, int partitions) { return Math.floorMod(key.hashCode(), partitions); }
partition("order-7", 4) == partition("order-7", 4)      // true, always the same
IntStream.range(0, 1000).boxed().collect(java.util.stream.Collectors.groupingBy(i -> partition("order-" + i, 4), TreeMap::new, java.util.stream.Collectors.counting()))
// {0=248, 1=250, 2=252, 3=250}
```

(Kafka uses a different hash function, the principle's the same.)

:::quiz
questions:
  - q: "4 partitions, a group with 6 workers. How many are working?"
    options: ["4. Two have nothing to do", "6", "2", "24"]
    answer: 1
    why: "The number of partitions is the upper limit. So plan somewhat more from the beginning, since increasing it later mixes up the assignment."
  - q: "The key is the country. 80% of customers are from India. What happens?"
    options: ["Nice and orderly", "It distributes itself", "One partition gets 80% of everything, the others are bored: a hot partition", "Error"]
    answer: 3
    why: "Take something with many different values, as fine as the order allows."
:::

## The bookmark

The bookmark's called **offset**. When do you move it?

:::order
prompt: "The safe order"
items:
  - "Fetch the message"
  - "Process it (database, committed)"
  - "Move the offset on"
why: "If it crashes between 2 and 3, the message comes again. The other way round (note first, then process) it'd be lost. Duplicates are the lesser evil."
:::

In Spring, `@KafkaListener` does it like this by itself, if your method returns without an exception:

```text
@KafkaListener(topics = "orders", groupId = "warehouse")
@Transactional
void on(OrderPaid event) {
    if (!seen.insertIfNew(event.id())) return;       // known already? then done
    warehouse.reserve(event.orderId());
}
```

The first line is what makes duplicates harmless: message ID with `UNIQUE`, in the same transaction as the effect.

What about "exactly once"? Kafka can do that for reading from Kafka and writing **to Kafka**. As soon as an email or your database is involved, you need the line above again.

## Broken messages

Message 501 has no order number. The method throws. Kafka delivers it again. It throws. Again. 502 to 90,000 are waiting behind it.

:::sort
prompt: What do you do?
buckets: [Repeat with a pause, Put aside at once, Skip]
items:
  - {text: "The database can't be reached at the moment", into: Repeat with a pause, why: "It's not the message's fault. The next would fail too."}
  - {text: "The JSON can't be read", into: Put aside at once, why: "Won't get better on the tenth attempt. Into the dead letter topic, with the reason."}
  - {text: "Message ID already processed", into: Skip, why: "Success, not an error."}
  - {text: "The order doesn't exist (yet)", into: Repeat with a pause, why: "Perhaps the other topic is behind. After a few attempts, put it aside."}
:::

:::note
kind: warning
title: A dead letter topic isn't a rubbish bin
text: "Without an alarm on it, orders disappear there and nobody notices for months. Rule: more than 0 → somebody looks. And build the way back in from the beginning: repair, feed them in again."
:::

## The number that counts: lag

**Lag** = newest line minus bookmark. How far behind are you?

:::bars
title: Lag of a group during the evening peak
unit: thousand
caption: "An example. 500 per second come in, 400 are processed: 100 more each second."
items:
  - {label: "18:00", value: 0}
  - {label: "18:10", value: 60}
  - {label: "18:20", value: 120}
  - {label: "18:30", value: 180}
:::

What helps: more workers (up to the number of partitions), process in batches (`max.poll.records`, one INSERT for 500), remove slow calls. Better than counting in messages is **time**: "the oldest one is 7 minutes old". Everybody understands that.

And watch out: whoever needs longer than `max.poll.interval.ms` (5 minutes) for a batch is regarded as dead. The partition goes to somebody else, who begins the same batch, also takes too long … An endless loop with a perfectly green log.

:::video
youtube_id: lAdG16KaHLs
title: "Kafka Consumer and Consumer Groups Explained"
channel: Stephane Maarek
minutes: 5
why: "Groups, partitions and offsets in five minutes."
:::

:::think
prompt: |
  The team wants to convert everything to events: "The app sends *CreateOrder* to Kafka, and somebody creates the order. That decouples." When you click "Buy", what then does the user see? When are events good, and when is a simple call better?
answer: |
  The user sees: "Your order's being processed." And then? Was the product still available? What's the order number? The app doesn't know, it has to ask, or be notified. If the consumer's 5 minutes behind, the user looks at a spinning circle for 5 minutes, and orders again.

  Distinguish by the **question**:

  - "Do I need the answer now, in order to go on?" → **Call.** Create an order, check the stock, log in.
  - "Something's happened, whoever's interested may know" → **Event.** Order created → email, warehouse, statistics, loyalty points.

  And by the **name**: `CreateOrder` is a *command* to one recipient, in disguise. `OrderCreated` is a *fact*, in the past tense. If you have to wait for a result, it was a call.

  So usually: `POST /orders` as a normal call, saves and answers at once with a number. In the same transaction an outbox row `OrderCreated`. From there on, everything else is asynchronous.

  Decoupling has a price that you should name: a process now runs through five services, and nobody sees it in one place. You need trace IDs in the messages, a schema that's looked after, and a plan for "the warehouse is 20 minutes behind". For three services and 50 orders a day it's more effort than benefit.
:::
