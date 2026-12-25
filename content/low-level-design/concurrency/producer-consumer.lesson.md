---
title: A queue in between
level: intermediate
minutes: 12
summary: "One cooks, one serves, and between them is a counter for ten plates. The most useful pattern there is for concurrency, with three questions that decide whether it holds."
outcomes:
  - Decouple two speeds with a queue
  - Choose the size of a queue, and what happens when it's full
  - Stop a system without losing anything
  - Keep the order where it matters
key_points:
  - The queue lets both work at their own pace, and is the only thing they share.
  - A queue without a limit hides the problem until the memory is full.
  - When full, there are three choices. Wait, drop, refuse. Choose deliberately.
  - Whoever sends something no longer touches it. So it needs no lock.
  - Several consumers overtake each other. Same key, same consumer.
references:
  - {kind: article, title: "Share Memory By Communicating", url: "https://go.dev/blog/codelab-share", source: Go, minutes: 8, why: "The idea of passing on rather than sharing, with an example before and after."}
  - {kind: article, title: "Go Concurrency Patterns: Pipelines and cancellation", url: "https://go.dev/blog/pipelines", source: Go, minutes: 25, why: "Several stages one after another, and how to shut them down cleanly."}
  - {kind: article, title: "Queues Don't Fix Overload", url: "https://ferd.ca/queues-don-t-fix-overload.html", source: Fred Hebert, minutes: 12, why: "Explains with the picture of a kitchen sink why a bigger queue doesn't help."}
  - {kind: article, title: "Applying Back Pressure When Overloaded", url: "https://mechanical-sympathy.blogspot.com/2012/05/apply-back-pressure-when-overloaded.html", source: Martin Thompson, minutes: 8, why: "How to work out the size of a queue from the response time you're aiming for."}
interview:
  - q: How big should the queue be?
    level: advanced
    a: "I calculate backwards from how long something may wait. If the consumers manage 200 a second and nothing should wait longer than half a second, 100 is the limit. More would only mean that things are processed that nobody's waiting for any more. The queue is there to smooth out short peaks. If it's always full, I need more consumers, and if it's always empty, it could be smaller. I'd monitor the fill level and the age of the oldest entry."
  - q: How do you shut down without losing messages?
    level: intermediate
    a: "From front to back. First the producers stop accepting anything. Then I close the queue, or put in one end marker per consumer. The consumers finish what's still in it, and I wait for them, with a time limit. Whatever isn't done by then I write away, or it was never confirmed at the source and is delivered again. The mistake would be to stop the consumers first."
---
A dosa stall at a railway station in Chennai. One person at the griddle, one at the counter. If the cook had to hand each dosa over in person, they'd stand there with a hot dosa in hand whenever a customer is looking for change.

So there's a **shelf** in between. The cook puts down, the counter takes. Each at their own pace.

```python
q = queue.Queue(maxsize=10)          # the shelf

def cook():
    while orders_coming():
        q.put(make_dosa())           # waits if the shelf is full

def counter():
    while True:
        serve(q.get())               # waits if the shelf is empty
```

No lock to be seen. It's inside the queue, along with the waiting and waking that would otherwise have to be written by hand.

:::slides
title: The queue shows you what's wrong
nodes:
  p: worker 0,1.5 Cook
  q: queue 5,1.5 Shelf | 10 places
  c1: user 10.4,0 Counter 1
  c2: user 10.4,3 Counter 2
frames:
  - title: "Mostly empty"
    text: "The counter is faster and waits. That's fine, everything is handed over at once."
    links: ["p ~> q", "q ~> c1"]
    hot: [c1]
  - title: "Goes up and down"
    text: "A train arrives, the shelf fills, and empties again. **That's what it's there for.**"
    links: ["p ~> q: peak", "q ~> c1"]
    hot: [q]
  - title: "Always full"
    text: "The counter can't keep up. A bigger shelf would only be full a little later. You need a second counter."
    links: ["p ~> q", "q ~> c1", "q ~> c2: new"]
    hot: [c2]
:::

## Without a limit

`queue.Queue()` without a number has no limit. 1,000 come in per second, 800 are processed. 200 are left over, **every second**.

After an hour there are 720,000 in it. At 10 KB each that's 7 GB. And the newest waits for 720,000 ÷ 800 = **15 minutes**, although whoever sent it gave up after 30 seconds. At some point the memory is full, the program dies, **and all 720,000 are gone.**

A limit doesn't create a problem. It shows it early, while it's still small.

## Full: what now?

:::compare
title: Three honest answers
tabs:
  - label: Wait
    text: |
      `q.put(x)`: the producer stands still until there's room. It's slowed down to the speed of the consumers. This is called **backpressure**.

      Right if the producer **can** wait: it's reading a file or a database.
  - label: Drop
    text: |
      `q.put_nowait(x)` and on error count it.

      Right if a new value replaces the old: temperature every second, a mouse position, normal log lines. **Counting is compulsory.**
  - label: Refuse
    text: |
      "Too much going on, please try again later" (HTTP 429 or 503).

      Right if somebody's waiting on the other end. A quick no is better than an answer after 15 minutes.
:::

:::sort
prompt: The queue is full. What do you do?
buckets: [Wait, Drop and count, Refuse]
items:
  - {text: "Import a file with 5 million lines", into: Wait, why: "The file isn't going anywhere."}
  - {text: "A customer presses 'Order'", into: Refuse, why: "Never drop silently! And don't let them wait without limit."}
  - {text: "Position of a delivery rider every 2 seconds", into: Drop and count, why: "In two seconds, there's a better one. Drop the oldest."}
  - {text: "Copy between two databases", into: Wait, why: "No line may be missing, and nobody's standing beside it with a stopwatch."}
:::

## Closing time

:::order
prompt: "Shut down the stall without a dosa staying behind."
items:
  - "Accept no more orders"
  - "The cook finishes what's on the griddle, and puts it on the shelf"
  - "The cook puts one sign 'closing time' on the shelf for each counter"
  - "Each counter serves until it reaches its sign, then goes home"
  - "Whoever's running it waits until all have gone, with a time limit"
why: "**From front to back.** Whoever sends the counters home first leaves a full shelf. One sign **per** counter, because each takes only one. Newer Python versions have `q.shutdown()` for it, and in Go you close the channel."
:::

:::note
kind: warning
title: In Go, only the sender closes
text: "Closing means \"nothing more is coming\", and only the sender knows that. Whoever still sends into a closed channel crashes. With several senders, somebody waits until all have finished (`WaitGroup`) and then closes once."
:::

## Passed on is passed on

As soon as the dosa is on the shelf, the cook doesn't touch it any more. At every moment it belongs to **one** person. That's why nobody needs a lock for it.

In code: after `q.put(order)`, don't change `order` any more. If you do (`order.status = "sent"`), you've got a race, despite the queue. If in doubt, pass on something unchangeable.

## Overtaking

Three messages for the same account: *deposit 100, withdraw 80, close*. Three consumers. Each takes one. **The third finishes first**, and the account is closed before the deposit is there.

The queue hands out in order, but several people finish in a different order. If it matters: everything with the same key to the same consumer. One queue per consumer, and `hash(account) % 3` decides which.

:::quiz
questions:
  - q: "Your queue has been at 100% for days. What helps?"
    options: ["Make it ten times as large", "Remove the limit", "More or faster consumers, or accept less", "Faster producers"]
    answer: 3
    why: "A queue balances fluctuations but not a permanent imbalance. If it's always full, it only adds waiting time."
  - q: "What goes wrong with 'same account, same consumer' if one account makes up 60% of all messages?"
    options: ["Nothing", "Its consumer is overloaded while the others are resting", "The order gets lost", "The hash stops working"]
    answer: 2
    why: "Order costs parallelism. You know that from hot partitions in Kafka. Either accept it, or find out whether everything on this account really has to be in order."
:::

:::video
youtube_id: tEwNXnAmc9c
title: "Producer Consumer Pattern - With Java Example"
channel: Jakob Jenkov
minutes: 20
why: "The pattern drawn first, then built with a blocking queue. The code is Java, the idea is the same everywhere."
:::

:::think
prompt: |
  You process uploaded videos: upload → convert (2 minutes of computing) → notify. Someone suggests a queue in memory between upload and conversion. What do you say? How would you decide on size and behaviour, and what changes if the server restarts?
answer: |
  **Memory is the wrong place.** With one conversion taking 2 minutes, entries stay in the queue for minutes to hours. If the server is restarted (every deployment!), they're all gone, and people wait for a video that will never be finished.

  So a **durable** queue: a table in the database, or SQS or RabbitMQ. In it is just "video 77 is in storage under this path", not the video itself.

  **Confirmation only after finishing.** If a worker dies in the middle, the task becomes visible again after a while, and another does it. So converting twice mustn't do any harm (same target name, overwrite).

  **Size:** with 10 workers it's 5 videos a minute. I'd show people their position: "about 12 minutes". Refusing a finished upload would be bad. But if it's more than, say, two hours, I'd get more workers automatically, and report it.

  **A memory queue does still make sense** inside a worker: between "read from storage" and "convert", with a size of 2, so that computing never waits for the network. If that's lost, it doesn't matter, because the task hasn't been confirmed yet.
:::
