---
title: The courier dispatch desk
level: advanced
minutes: 11
summary: "Nobody hires a new courier for every parcel. There are eight, a shelf for parcels waiting, and a rule for when the shelf's full. That's a thread pool, and the third part is the one everybody forgets."
outcomes:
  - Set up a pool with a bounded queue
  - Estimate its size
  - Say what should happen when it's overloaded
  - Shut it down in an orderly way
key_points:
  - Pool = workers + queue + a rule for when it's full.
  - An unbounded queue turns overload into a memory problem.
  - Computing takes cores, waiting takes cores × (1 + wait/compute).
  - Separate pools for separate concerns.
  - Without get(), exceptions vanish.
references:
  - {kind: docs, title: "ThreadPoolExecutor", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ThreadPoolExecutor.html", source: Oracle, minutes: 15, why: "The class comment explains core, maximum, queue and rejection better than most books."}
  - {kind: docs, title: "About Pool Sizing", url: "https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing", source: HikariCP, minutes: 10, why: "Why ten database connections are often faster than a hundred."}
  - {kind: article, title: "Handling Overload", url: "https://sre.google/sre-book/handling-overload/", source: Google, minutes: 20, why: "What it means to reject in good time rather than collapse."}
interview:
  - q: What's wrong with Executors.newFixedThreadPool in production?
    level: intermediate
    a: "Its queue has no upper limit. If tasks come in faster than they're processed, it grows until memory runs out, and beforehand every task waits longer and longer, even those whose caller has long given up. I create a ThreadPoolExecutor myself with an ArrayBlockingQueue and a rejection rule, usually throw or let the caller do it, and measure the queue length."
  - q: How do you determine the size of a pool?
    level: intermediate
    a: "For pure computing about the number of cores. For waiting, cores times one plus the ratio of waiting to computing. With 8 cores, 10 ms computing and 90 ms waiting that would be 80. But that's only a start, often the bottleneck's behind it, 80 threads are no use with 20 database connections. So calculate, then a load test. With virtual threads the question shifts, there I limit the resource with a semaphore."
---
A courier service in Bengaluru. For every parcel, hire a new courier, train them, and let them go afterwards? Nobody does that. There's a **dispatch desk**:

- **8 couriers** who are there all day,
- a **shelf** for 100 parcels waiting,
- and a sign: **"Shelf full: please go to the branch next door."**

The sign is the most important thing. Without it, parcels pile up into the street.

```java
import java.util.concurrent.*;
var pool = new ThreadPoolExecutor(
    8, 8,                                          // couriers: core and maximum
    0L, TimeUnit.SECONDS,
    new ArrayBlockingQueue<>(100),                 // the shelf
    new ThreadPoolExecutor.AbortPolicy());         // the sign: throw RejectedExecutionException

Future<Integer> f = pool.submit(() -> 6 * 7);
f.get()                                            // 42
```

:::slides
title: What happens as it gets fuller
nodes:
  c: crowd 0,1.4 Tasks
  q: queue 4.6,1.4 Shelf | 100
  w: worker 9.4,1.4 8 couriers
  x: guardrail 4.6,3.6 Full | rejected
frames:
  - title: "Quiet"
    text: "A courier's free, the task starts at once."
    links: ["c ~> q", "q ~> w"]
    hot: [w]
  - title: "Busy"
    text: "All eight out. Tasks wait on the shelf. That's fine for short peaks."
    links: ["c ~> q", "q -> w"]
    hot: [q]
  - title: "Too much"
    text: "Shelf full. Now a **decision** is needed, and it's better to make it calmly beforehand."
    links: ["c ~> x", "q -> w"]
    hot: [x]
:::

:::compare
title: Full. And now?
tabs:
  - label: Reject (AbortPolicy)
    text: |
      Throws an exception. The caller says "503, please try again later". Honest, and protects the rest. Usually right in services.
  - label: Do it yourself (CallerRunsPolicy)
    text: |
      Whoever brings the parcel delivers it themselves. In the meantime they can't bring any more: this slows down the source by itself. Good for imports.
  - label: Throw away
    text: |
      `DiscardPolicy`, silently. Only for things that really don't matter.
  - label: Unlimited shelf
    text: |
      `Executors.newFixedThreadPool(8)` does this. Nobody notices anything, until the memory's full. And by then, every parcel's been waiting for two hours.
:::

:::quiz
questions:
  - q: "`ThreadPoolExecutor(8, 50, …, new LinkedBlockingQueue<>())`, unlimited queue. How many threads will there be at most?"
    options: ["50", "58", "8: beyond the core, new ones only come when the queue's full, and it never will be", "Unlimited"]
    answer: 3
    why: "A trap that surprises even experienced people. The order is: core → queue → up to maximum → reject."
  - q: "`pool.submit(() -> { throw new RuntimeException(\"x\"); });`. What's in the log?"
    options: ["Nothing: the exception's in the Future, and nobody called get()", "The stack trace", "A warning", "The program ends"]
    answer: 1
    why: "Either check the Future, or catch and log inside the task itself. Otherwise errors disappear for months."
:::

## How many couriers?

**Only computing:** as many as cores. More don't help.

**Mostly waiting** (database, network): while one waits, another can work.

> threads ≈ cores × (1 + waiting time / computing time)

8 cores, 10 ms computing, 90 ms waiting: 8 × (1 + 9) = **80**.

:::bars
title: "Threads for 8 cores and 10 ms of computing per task"
unit: threads
caption: "By the formula. It's the start for a load test and not the result of one."
items:
  - {label: "0 ms waiting", value: 8}
  - {label: "10 ms waiting", value: 16}
  - {label: "90 ms waiting", value: 80}
  - {label: "490 ms waiting", value: 400}
:::

But look at what comes **after** it. 80 couriers and a loading ramp for 10: then 70 stand in front of the ramp. If your database has 10 connections, that's the limit.

## Not all in one pool

:::diagram
title: One slow customer mustn't block everybody
nodes:
  a: service 0,1.4 Service
  p1: queue 4.8,0 Pool payment | 20
  p2: queue 4.8,2.8 Pool recommendations | 5
  s1: service 9.8,0 Payment provider
  s2: service 9.8,2.8 Recommendations | hangs
links: ["a -> p1", "a -> p2", "p1 -> s1", "p2 ..> s2"]
hot: [p2]
caption: "If recommendations hangs, 5 threads hang. Payment goes on. With one shared pool, all 25 would soon be stuck."
:::

As in a ship: bulkheads, so that one leak doesn't flood everything.

:::sort
prompt: "Which pool?"
buckets: [As many as cores, More than cores, Virtual threads]
items:
  - {text: "Shrinking images", into: As many as cores, why: "Pure computing."}
  - {text: "10,000 web addresses to check", into: Virtual threads, why: "Nearly only waiting. (Java 21 and later, next but one lesson.)"}
  - {text: "Reports: database plus some calculating", into: More than cores, why: "Mixed. Formula, then measure, and mind the connections."}
:::

## Closing time

```java
pool.shutdown();                                   // accept nothing new, finish the rest
if (!pool.awaitTermination(20, TimeUnit.SECONDS)) pool.shutdownNow();   // then interrupt
```

Since Java 19, a pool can also be put in a `try (…)`, then `close()` waits. Forget to shut down, and a small program never ends, since the couriers are still waiting for parcels.

:::order
prompt: "A pool for production"
items:
  - "Limit the queue"
  - "Decide what happens when it's full"
  - "Name the threads"
  - "Measure: queue length, active threads, rejections"
  - "Shut it down in an orderly way"
why: "A growing queue is the earliest warning sign there is. It comes minutes before the first complaint."
:::

:::note
kind: warning
title: Waiting for yourself
text: "A task in the pool hands in a second task to the **same** pool and waits for it. If all eight couriers do this at once, nobody's left for the second ones. Everything stands still, without a lock and without an error message."
:::

:::video
youtube_id: 6Oo-9Can3H8
title: "Java ExecutorService - Part 1 - Introduction"
channel: Defog Tech
minutes: 10
why: "Shows from the inside how pool and queue work together."
:::

:::think
prompt: |
  Your service has a pool with 20 threads and an unlimited queue. Each task takes 200 ms. Normally 50 tasks per second come in, during a sale 150. The sale lasts 10 minutes. What happens, how long until things are normal again, and what should the queue's limit have been?
answer: |
  **Capacity:** 20 threads / 0.2 s = 100 tasks per second.

  - Normally: 50 of 100. Relaxed.
  - Sale: 150 come, 100 go. Every second **50 are left over**. After 600 seconds: 30,000 in the queue.
  - Whoever comes last waits 30,000 / 100 = **300 seconds**. Five minutes! The user pressed "Reload" long ago, so the task was put in *once more*.
  - Afterwards: 50 come, 100 go, so 50 a second are reduced. 30,000 / 50 = **another 10 minutes** until it's empty.

  The sale lasted 10 minutes, the disturbance 20. And in the second half, nearly only results are calculated that nobody's waiting for any more.

  **The limit:** how long is a user prepared to wait? Say 2 seconds. In 2 seconds the pool manages 200 tasks. So a queue of about **200**. Everything beyond that: "At the moment there's a lot going on, please try again", at once instead of after five minutes.

  Then 100 per second are served quickly, and 50 get a clear no. Not nice, but much better than 150 who are all left hanging.

  And of course: 150 per second × 0.2 s = 30 threads would've been enough, **if** what's behind it can take that. This calculation (rate × duration = simultaneous) is called Little's law, and you'll need it often.
:::
