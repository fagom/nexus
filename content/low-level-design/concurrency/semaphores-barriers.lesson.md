---
title: Counting and meeting up
level: advanced
minutes: 11
summary: "At most twenty vehicles on the mountain road. Carry on only when all five have reported. Then start the next round together. Three tools, three questions."
outcomes:
  - Limit how many do something at the same time
  - Avoid losing permits when there are errors
  - Tell latch, barrier and semaphore apart by their question
  - Choose the simplest tool for a task
key_points:
  - A semaphore counts permits. Whoever has none waits.
  - It has no owner. Anyone can give back, so mistakes stay quiet.
  - A latch opens once, when N things have happened.
  - A barrier lets a group meet, over and over again.
  - Capacity, completion, rounds, exclusion. Name the question, and the tool follows.
references:
  - {kind: article, title: "The Little Book of Semaphores", url: "https://greenteapress.com/wp/semaphores/", source: Allen B. Downey, minutes: 120, why: "The classic, free, with puzzles from simple to devilish."}
  - {kind: paper, title: "Operating Systems: Three Easy Pieces, Semaphores", url: "https://pages.cs.wisc.edu/~remzi/OSTEP/threads-sema.pdf", source: Arpaci-Dusseau, minutes: 30, why: "Builds a lock, a queue and a reader-writer lock from semaphores."}
  - {kind: docs, title: "threading: Semaphore and Barrier objects", url: "https://docs.python.org/3/library/threading.html", source: Python, minutes: 10, why: "Semaphore, BoundedSemaphore, Barrier and Event with examples."}
  - {kind: docs, title: "java.util.concurrent", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/package-summary.html", source: Oracle, minutes: 15, why: "Semaphore, CountDownLatch, CyclicBarrier and Phaser at a glance."}
interview:
  - q: What's the difference between a mutex and a semaphore with one permit?
    level: advanced
    a: "The owner. A mutex belongs to the thread that took it, and only that one may give it back. Many check this and also pass on priority. A semaphore just counts. Any thread can release, including one that never took it. So it's suited to signalling between threads and to counting, and a mutex to protecting data. If I use a semaphore as a lock, nobody notices when somebody releases once too often, and then two are inside."
  - q: How do you limit calls to a provider to 10 at the same time, over all your servers?
    level: staff
    a: "A semaphore in memory only counts within one process. With 5 servers I can simply give each 2 permits, that's simple and good enough if the load is even. If it has to be exact, I need a shared counter, for example in Redis, with permits that expire, because a server can crash while holding one. I'd clarify first whether the provider means simultaneous calls or calls per second. The second is a rate limit and a different tool."
---
A single-lane road up to a temple near Madurai, on a festival morning. If two thousand vehicles set off at once, nobody gets anywhere. A traffic constable lets up **twenty at a time**. One comes down, the next may go. Everyone gets there faster.

## Semaphore: twenty permits

```python
slots = threading.Semaphore(20)

def query(sql):
    with slots:                      # take a permit, or wait
        return db.execute(sql)       # permit goes back, errors included
```

A hundred threads want to go to the database, which can only manage twenty well. Without a limit, all 100 get slower. With a semaphore, 20 are fast and 80 wait in an orderly way.

:::slides
title: A counter with a waiting room
nodes:
  w: crowd 0,1.5 100 threads
  s: guardrail 5.6,1.5 Semaphore
  d: db 11.2,1.5 Database
frames:
  - title: "Permits are there"
    text: "Counter at 20. Each one that goes in lowers it by one."
    links: ["w ~> s", "s ~> d: 1 of 20"]
    hot: [s]
  - title: "Counter at 0"
    text: "Number 21 goes to sleep. The database has exactly as much to do as it can manage."
    links: ["w ..> s: 80 waiting", "s ~> d: 20 of 20"]
    hot: [w]
  - title: "One is finished"
    text: "The permit comes back, and the next one is woken."
    links: ["d ~> s: permit back", "w ~> s"]
    hot: [s]
:::

In Go you use a channel with a capacity for it: `slots <- struct{}{}` takes a place, `<-slots` frees it.

## The permit that never comes back

```python
slots.acquire()
result = db.execute(sql)       # error!
slots.release()                # never reached
```

19 permits left. The next error, 18. After a few days, zero: **the service stands still, and nothing is in the log.** A lock would have hung at the very first error, and you'd have noticed at once. A semaphore bleeds to death slowly.

:::sort
prompt: Safe or a leak?
buckets: [Safe, Leaks or miscounts]
items:
  - {text: "with slots: …", into: Safe, why: "Gives back in any case."}
  - {text: "acquire(), then try: … finally: release()", into: Safe, why: "acquire just before the try. If it's inside and fails, a permit is given back that was never taken."}
  - {text: "release() at the end of the function, with an early return in the middle", into: Leaks or miscounts, why: "The early return skips it."}
  - {text: "release() once in the function and once in the error handler, and sometimes both run", into: Leaks or miscounts, why: "Suddenly there are 21 permits. `BoundedSemaphore` would report it."}
:::

## Start at zero: a signal

A semaphore doesn't have to start full. With **zero** permits, the first one that wants to go through waits, until someone else releases. "B only after A":

```python
ready = threading.Semaphore(0)

def loader():  load_data(); ready.release()
def server():  ready.acquire(); serve()
```

It's something no lock can do, because here one thread takes and **another** one gives. If several are to wait for the same event, `Event` is better: it stays open.

## Latch: when all have reported

You start five workers and want to carry on when **all** are finished. A counter at 5, each one lowers it, and at 0 the door opens. **Once, for good.**

:::compare
title: Latch or barrier?
tabs:
  - label: Latch
    text: |
      **One waits for N events.**

      Java: `CountDownLatch` · Go: `WaitGroup` · Python: simply `join()` on all, or a `TaskGroup`.

      Whoever has reported doesn't wait, but goes home. Doesn't close again.
  - label: Barrier
    text: |
      **N wait for each other.**

      Four hikers agree: at every rest spot we wait until everyone's there. Then on together. At the next one, the same again.

      Python: `threading.Barrier(4)` · Java: `CyclicBarrier`. Closes again by itself.
  - label: What for?
    text: |
      A weather simulation: four threads each calculate a quarter of the map for 10:00. For 10:01 each needs the **edges of its neighbours**. So: calculate, barrier, exchange edges, barrier, next minute.
:::

:::order
prompt: "One minute in the weather simulation, for each of the four threads"
items:
  - "Calculate your own quarter for the next minute into a new array"
  - "Barrier: wait until all four have finished calculating"
  - "Swap old and new, and read the neighbours' edges"
  - "Barrier: wait until all have read"
  - "Begin the next minute"
why: "Without the first barrier, a fast one would read edges that haven't been calculated yet. The slowest determines the pace, so make the quarters the same amount of work."
:::

:::note
kind: warning
title: If one never arrives
text: "Three stand at the barrier, and the fourth has crashed. Without a time limit, they wait forever. Python's `Barrier` takes a `timeout`, then the barrier is \"broken\" and **all** get an error. That's as it should be, because better all stop than three stand around in silence."
:::

## Which question are you asking?

:::diagram
title: Four questions, four tools
nodes:
  a: doc 0,0 "How many at once?" | capacity
  b: doc 0,1.4 "Are all finished?" | completion
  c: doc 0,2.8 "All there for the next round?"
  d: doc 0,4.2 "Only one at a time?" | protecting data
  s: guardrail 8,0 Semaphore
  l: guardrail 8,1.4 Latch, join
  r: guardrail 8,2.8 Barrier
  m: guardrail 8,4.2 Mutex
links: ["a -> s", "b -> l", "c -> r", "d -> m"]
caption: "Say the question out loud before you name a tool. In an interview, that's half the answer."
:::

:::quiz
questions:
  - q: "A web crawler should fetch at most 5 pages at once from the same site. What do you take?"
    options: ["One mutex per site", "A barrier with 5", "A latch with 5", "A semaphore with 5 permits per site"]
    answer: 4
    why: "The question is \"how many at once?\", and separately for each site. So a dictionary from site to semaphore."
  - q: "Five threads load data. The program should start when all are done. Later, four more loading rounds follow. What about a latch?"
    options: ["Works for all rounds", "Works once, for each further round you need a new one", "Doesn't work at all", "Is the same as a semaphore with 5"]
    answer: 2
    why: "A latch doesn't close again. For recurring rounds of the same group, take a barrier."
:::

:::video
youtube_id: ukM_zzrIeXs
title: "What is a semaphore? How do they work? (Example in C)"
channel: Jacob Sorber
minutes: 13
why: "Shows both uses, limiting and signalling, with a small running program."
:::

:::think
prompt: |
  Your service may only make 10 calls at the same time to a payment provider. You use a semaphore. One day the provider gets slow, 200 ms become 20 s. What happens to your service, even though the semaphore does exactly what it should? What do you add?
answer: |
  **The numbers:** 10 permits ÷ 0.2 s = 50 calls a second at most. At 20 s it's only **0.5 a second**. If 30 requests a second come in, 29.5 more are waiting each second. After a minute there are about 1,770 threads or tasks in front of the semaphore, each with a customer who gave up long ago. At some point, memory or threads run out, and **pages that have nothing to do with payments** also stop working.

  The semaphore protects the provider. Nobody's protecting us.

  **Add:**

  1. **A time limit when waiting for the permit:** `slots.acquire(timeout=1)`. Whoever doesn't get one gets an honest "please try again shortly".
  2. **A time limit on the call itself**, for example 3 s, so that permits come back.
  3. **A limit on those waiting:** if there are already 50, reject straight away.
  4. When nearly everything fails, stop trying for a while (*circuit breaker*).

  Points 1 to 3 together are the difference between "payment is currently slow" and "the entire shop is down".
:::
