---
title: A fixed crew
level: advanced
minutes: 13
summary: "A caterer doesn't hire a new cook for every plate. How big a pool should be, where its errors disappear to, how to stop work, and why one pool for everything is dangerous."
outcomes:
  - Work out the size of a pool from computing and waiting time
  - Collect results and errors reliably
  - Stop work that nobody's waiting for any more
  - Keep a slow neighbour from paralysing everything
key_points:
  - A pool has two limits, the number of workers and the length of the queue. Set both.
  - "For computing: as many as cores. For waiting: more, as many as the other side can take."
  - A future nobody reads swallows its error.
  - You can only ask work to stop. It has to look now and then.
  - One pool per dependency, so that a slow one only blocks itself.
references:
  - {kind: docs, title: "concurrent.futures", url: "https://docs.python.org/3/library/concurrent.futures.html", source: Python, minutes: 15, why: "ThreadPoolExecutor and ProcessPoolExecutor, including the example of a deadlock with nested tasks."}
  - {kind: article, title: "About Pool Sizing", url: "https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing", source: Brett Wooldridge, minutes: 12, why: "Why a small pool of database connections is usually faster than a large one."}
  - {kind: article, title: "Go Concurrency Patterns: Context", url: "https://go.dev/blog/context", source: Go, minutes: 15, why: "How cancelling and time limits are passed through all layers."}
  - {kind: docs, title: "Bulkhead pattern", url: "https://learn.microsoft.com/en-us/azure/architecture/patterns/bulkhead", source: Microsoft, minutes: 8, why: "Dividing up a ship so that one leak doesn't sink all of it."}
interview:
  - q: How many threads for a service that calls an API for 200 ms and computes for 10 ms per request, on 8 cores?
    level: advanced
    a: "The rule of thumb is cores times one plus waiting over computing, so 8 times 21, about 170. That's how many it takes for the cores to be busy. But that would also mean around 800 calls a second to the API. If it only allows 100 at the same time, 100 is my limit, whatever the formula says. So I take the smaller of the two, measure, and see where the throughput stops rising."
  - q: A user closes the browser while your service is working for them. What should happen?
    level: advanced
    a: "Ideally the work stops, because nobody will see the result. For that, the request carries a context or a cancellation token which is passed on to every step. Before each expensive step the code looks whether it's still wanted, and database and HTTP calls get it as well. What I don't cancel is something with a side effect that has already begun, such as a payment. That runs to its end."
---
A caterer in Hyderabad. For every plate they hire a cook, train them for an hour, have them cook one plate and send them home. With 300 plates at the same time, 300 cooks are standing in the kitchen and nobody can move.

A sensible caterer has **twelve cooks and a board with orders**. Whoever's free takes the next slip.

```python
pool = ThreadPoolExecutor(max_workers=12)
future = pool.submit(resize, photo)       # hang up a slip, back at once
...
result = future.result(timeout=5)         # wait for it
```

:::diagram
title: The parts
nodes:
  c: service 0,1.5 Your code
  q: queue 5,1.5 Board | limited!
  w1: worker 10,0 Worker 1
  w2: worker 10,1.5 Worker 2
  w3: worker 10,3 Worker 3
  f: doc 5,4 Future | the claim ticket
links: ["c -> q: submit", "q -> w1", "q -> w2", "q -> w3", "w3 -> f: result", "f -> c"]
hot: [q]
caption: "The future is like the ticket at a tailor's: not the shirt itself, but the right to pick it up."
:::

## How many workers?

It depends on what they do, **computing or waiting**.

- **Only computing:** as many as there are cores. A ninth on 8 cores doesn't make anything faster, they only take turns.
- **Lots of waiting:** more, because someone who's waiting needs no core.

```text
workers ≈ cores × (1 + waiting time ÷ computing time)

8 cores, 10 ms computing, 90 ms waiting  →  8 × (1 + 9) = 80
```

:::note
kind: warning
title: The formula only knows your side
text: "80 workers that all ask the database need 80 connections. If it has 16 cores, those 80 trip over each other in there. **So the real limit is often on the other side.** For database connections, small numbers (10 to 30) are surprisingly often the fastest."
:::

:::bars
title: Throughput with a growing pool
unit: per second
caption: "An example with a database behind it. From 20 on it no longer gets better, and at 200 it's worse, because everybody's fighting over the same thing."
items:
  - {label: "5 workers", value: 480}
  - {label: "20 workers", value: 1650}
  - {label: "60 workers", value: 1600}
  - {label: "200 workers", value: 900}
:::

## The board is full

The queue in front of the pool needs a limit too. In many libraries it has none by default, in Python's `ThreadPoolExecutor` as well. Then the tasks pile up until the memory is full.

When it's full, you know the choice: refuse, drop, or wait. Pools have a nice fourth one: **the caller does it themselves** (`CallerRunsPolicy` in Java). While they're cooking, they can't take on any new orders. It slows down by itself.

## Errors that nobody sees

```python
pool.submit(send_invoice, order)       # raises an exception
```

What happens? **Nothing.** The error is in the future, and nobody's looking at it. No log, no invoice, three weeks later somebody calls.

:::sort
prompt: Do you notice if the task fails?
buckets: ["Yes", "No"]
items:
  - {text: "pool.submit(work)", into: "No", why: "The future is thrown away along with the error in it."}
  - {text: "pool.submit(work).result()", into: "Yes", why: "result() raises the error again. But you're also waiting here, so without any concurrency."}
  - {text: "for f in as_completed(futures): f.result()", into: "Yes", why: "Hand them all in, then look at each one as it finishes."}
  - {text: "submit(work).add_done_callback(log_error)", into: "Yes", why: "If you don't want to wait. The callback has to look at f.exception()."}
:::

## Stopping

A customer closes the page. Their report is still being calculated for 40 seconds, for nobody.

You can't kill a thread, because it could be holding a lock or be in the middle of writing. You can only **ask**, and it has to look:

```python
def build_report(rows, stop: threading.Event):
    for i, row in enumerate(rows):
        if i % 1000 == 0 and stop.is_set():
            raise Cancelled()
        ...
```

In Go, a `context` does this and is passed through all functions. In Java it's the interrupt, and with asyncio `task.cancel()`.

And whoever's waiting for something from outside doesn't look. That's why **every call to the outside needs a time limit of its own**.

:::order
prompt: "A request has 2 seconds in total. How does this limit travel through your service?"
items:
  - "At the entrance, set an end: now + 2 s"
  - "Before the first call, calculate what's left, and give it as the time limit"
  - "The call takes 1.3 s, so 0.7 s are left"
  - "The second call gets 0.7 s and not 2 s again"
  - "If nothing's left, stop at once, without calling again"
why: "Pass on an **end** and not a duration. If every layer allows \"2 seconds\" of its own, three layers make 6, and the customer has long gone."
:::

## One slow one drags all along

One pool with 50 workers for everything. The product database answers in 5 ms. The recommendations hang: 30 seconds.

Every request also wants recommendations. After a few seconds, **all 50** are waiting for them. Now the home page can't be displayed either, although the database is perfectly healthy.

:::compare
title: One hall or bulkheads
tabs:
  - label: One pool
    text: |
      50 for everything. The slowest neighbour gets them all in the end. The whole ship sinks through one hole.
  - label: Separate pools
    text: |
      Products 30, payment 10, recommendations 10.

      The ten for recommendations hang. The others carry on. The page appears **without recommendations**, and hardly anyone notices.
  - label: The price
    text: |
      If the payment pool is resting, products can't use it. And you have to decide on several sizes.

      It's worth it for those that can fail, and for those that must never fail.
:::

:::quiz
questions:
  - q: "In a pool with 4 workers, 4 tasks are running. Each hands in a subtask to the same pool and waits for its result. What happens?"
    options: ["Nothing goes any further. All four wait for subtasks for which no worker is free", "It just takes longer", "The pool grows", "The subtasks have priority"]
    answer: 1
    why: "A deadlock without a lock. Either don't wait inside, or give subtasks a pool of their own."
  - q: "Do you still need a pool with light threads (virtual threads, goroutines)?"
    options: ["Yes, just the same", "No, there are no more limits", "Only for computing", "Not to save threads, but you still have to limit how many go to the database at once"]
    answer: 4
    why: "Threads are now cheap, and the database isn't. Take a semaphore for the scarce thing, and one thread per task."
:::

:::video
youtube_id: NgYS6mIUYmA
title: "Why thread pools even exist? and how to implement them?"
channel: Arpit Bhayani
minutes: 9
why: "Builds a small pool himself. After that, there's no magic left in it."
:::

:::think
prompt: |
  A nightly job sends 200,000 emails through a provider: 150 ms per call, at most 50 at the same time. The code: `for u in users: pool.submit(send, u)`, with a pool of 200. In the morning it says "done", and 11,000 people got no mail. What's behind it, and how do you rebuild it? How long does it need at least?
answer: |
  **Behind it:** 200 workers, but only 50 are allowed. The provider rejects the rest ("429 too many"), `send` raises an error, and that's in a future nobody reads. "Done" only means that everything was *handed in*. In addition, 200,000 entries were in an unlimited queue.

  **Rebuild:**

  1. Pool of **50** (or 45, to leave some room for others).
  2. Hand in blocks of say 1,000 and collect the results. That limits the queue.
  3. Look at every result. For "429" or a network error, try again a few times with growing pauses. For "address invalid", don't, but note it down.
  4. **Note for each person** that it's been sent, so that the job can carry on after a crash and nobody gets it twice.
  5. At the end: "188,900 sent, 60 failed for good, list here".

  **Duration at least:** 50 ÷ 0.15 s = 333 a second. 200,000 ÷ 333 = **600 s, so 10 minutes**. If the job "finishes" noticeably faster, that alone is a warning sign.
:::
