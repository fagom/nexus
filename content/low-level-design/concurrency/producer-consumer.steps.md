## 1
### Hand-off: decouple speed

Think of a busy dosa stall at a railway station in Chennai. The cook at the griddle makes dosas as fast as batter allows. A separate person at the counter hands them to customers and takes money, at whatever pace customers arrive. They don't pass each dosa directly from hand to hand, because then the cook would stand holding a dosa until the counter person is free, and the counter person would stand idle until the next one arrives. Instead, there is a **plate on the pass-through shelf** between them. The cook puts dosas on the plate and carries on; the counter person takes from it when ready.

That plate is a **queue**, and the arrangement is the **producer–consumer** pattern, probably the most useful concurrent shape there is. The caption: *"The producer and consumers never call each other; they meet at a queue."*

### The shape

```
producer ───▶ [ queue ] ───▶ consumer
(makes items)  (holds them)   (processes them)
```

The picture shows `producer`, `bounded queue` and `consumer 1`, with arrows `p>q` and `q>c1`.

### The code, smallest possible

```python
import queue, threading

q = queue.Queue(maxsize=100)          # a thread-safe bounded queue

def producer():
    for order in incoming_orders():
        q.put(order)                  # waits if the queue is full

def consumer():
    while True:
        order = q.get()               # waits if the queue is empty
        process(order)
        q.task_done()

threading.Thread(target=consumer, daemon=True).start()
producer()
q.join()                              # wait until everything queued has been processed
```

`queue.Queue` does the locking, waiting and waking (the condition variables from earlier) for you.

### What decoupling buys

| Benefit | Explanation |
|---|---|
| **Speed independence** | The producer need not wait for processing; the consumer need not wait for new items |
| **Smoothing bursts** | A spike of 1,000 orders in a second is absorbed by the queue and processed at a steady pace |
| **Separate scaling** | Add more consumers without changing the producer, or the reverse |
| **Failure isolation** | If a consumer crashes, items stay in the queue; the producer keeps going |
| **Simplicity** | Each side is a simple loop; no shared state except the queue |
| **Different kinds of thread** | A fast I/O thread produces; slow CPU threads consume |

### Where it appears

- **Web servers:** the accept thread produces connections; worker threads consume
- **Logging:** callers produce records; a writer consumes (the logging lesson)
- **Thread pools:** the submit call produces tasks; workers consume (next lesson)
- **Message brokers:** Kafka, RabbitMQ, SQS: the same pattern between services
- **Pipelines:** parse → transform → write, each stage a consumer of the one before and a producer for the next
- **UI event loops:** input events produce, the handler consumes
- **Print queues, email sending, video encoding jobs**

### The invariants

A correct queue gives you:

1. **Each item is delivered to exactly one consumer** (no duplicates, no loss), assuming no crashes
2. **FIFO order**: items leave in the order they entered (per queue)
3. **Thread safety**: no corruption with many producers and consumers
4. **Blocking behaviour**: `get` waits when empty, `put` waits when full (if bounded)

### Direct call versus queue

```python
# direct: the producer waits for processing, and is blocked by a slow consumer
for order in orders:
    process(order)

# queued: the producer returns immediately; processing happens elsewhere
for order in orders:
    q.put(order)
```

The direct form ties your response time to the slowest part of the work. The queue ends that coupling, at the cost of **the result not being available immediately**: the producer can't simply use the return value (use a future or a results queue; step 2) and errors are reported asynchronously.

### Reading the diagram

Three boxes: `producer`, `bounded queue` and `consumer 1`, joined by `p>q` and `q>c1`. **The producer never points at the consumer; both point at the queue.** Say what the producer is doing while the consumer is busy with a slow item.

### What an interviewer will push on

*"What is the producer–consumer pattern and why use it?"* "Producers put work on a queue and consumers take it off, so they run at independent speeds and never call each other. It absorbs bursts, lets me scale each side separately, isolates failures, and keeps each side simple."

*"How do you implement it?"* "A thread-safe blocking queue: put waits when full, get waits when empty. In Python `queue.Queue`, in Java a `BlockingQueue`, in Go a buffered channel. Underneath it's a lock and two condition variables."

> **New words**
> - **Producer:** a thread that creates items of work.
> - **Consumer:** a thread that processes items.
> - **Queue:** a first-in, first-out holding area.
> - **Decoupling:** letting parts work independently.
> - **Burst:** a sudden spike in arrivals.
> - **Pipeline:** stages connected by queues.

### Check yourself

**1. Name two benefits of putting a queue between producer and consumer.**
For example absorbing bursts and letting each side scale or fail independently.

**2. What does the producer lose compared with a direct call?**
An immediate result and immediate error reporting, since processing happens later elsewhere.

## 2
### Scale out: add consumers

If one consumer can't keep up, add more. The caption: *"Several consumers drain the same queue, each item going to exactly one."* The picture grows to `consumer 1`, `consumer 2`, `consumer 3` and a `results` box, with arrows `q>c1`, `q>c2`, `q>c3` and `c1>out`, `c2>out`, `c3>out`.

### Several workers, one queue

```python
q = queue.Queue(maxsize=100)
results = queue.Queue()

def worker(name):
    while True:
        item = q.get()
        try:
            results.put((item, process(item)))
        finally:
            q.task_done()

for i in range(3):
    threading.Thread(target=worker, args=(f"w{i}",), daemon=True).start()
```

When an item arrives, **exactly one** of the three waiting workers gets it: the queue's lock ensures that no two `get` calls return the same item. This is the **competing consumers** pattern (as opposed to publish-subscribe, where every subscriber gets a copy).

### How much speed-up?

If one consumer processes 100 items per second and the producer sends 250 per second, the queue grows by 150 per second without end. Three consumers handle 300 per second, which exceeds 250: the queue drains. **Rule:** total consumer capacity must exceed average arrival rate, with some headroom for bursts.

```
arrival rate λ = 250/s,  one consumer's rate μ = 100/s
consumers needed ≥ λ / μ = 2.5  → at least 3, and 4 to leave headroom (utilisation 62%)
```

Queueing theory says that as utilisation `ρ = λ / (n μ)` approaches 100%, waiting time shoots up, so aim for 60–80%.

### What scales and what doesn't

| Kind of work | Does adding consumers help? | Why |
|---|---|---|
| **I/O-bound** (calling APIs, database) | Yes, often many more consumers than cores | Waiting overlaps |
| **CPU-bound** in Python threads | **No**: the GIL; use processes | Only one thread computes at a time |
| **CPU-bound** in Go/Java/Rust | Up to about the number of cores | Beyond that, extra threads just switch |
| **A shared bottleneck downstream** (one database) | Only until the bottleneck saturates | More consumers add queuing in the database; cap with a semaphore |
| **A single ordered stream** | No (see step 7) | Order would be lost |

### Gathering results

Consumers produce output. Options:

1. **A results queue** (as above): one consumer thread collects
2. **Futures:** the producer attaches a `Future` to each item and the consumer sets its result: the caller can wait for *its* result

```python
from concurrent.futures import Future

def submit(item):
    fut = Future()
    q.put((item, fut))
    return fut

def worker():
    while True:
        item, fut = q.get()
        try:
            fut.set_result(process(item))
        except Exception as e:
            fut.set_exception(e)                # failure travels back to the caller
        finally:
            q.task_done()
```

3. **Write results somewhere shared** (a database, files) with proper locking
4. **Aggregate in each consumer privately**, then merge at the end (avoid sharing)

### The "poison" and "slow" item problems

- One huge item delays only the consumer that took it; others continue. With a single consumer it would delay everything: **another argument for several**
- A **poison pill** (an item that crashes the consumer every time) can kill all consumers one by one if you retry it blindly. Catch exceptions per item, count retries, and move bad items to a **dead-letter queue** after N failures

```python
def worker():
    while True:
        item = q.get()
        try:
            process(item)
        except Exception:
            if item.attempts < 3:
                item.attempts += 1
                q.put(item)                      # retry later
            else:
                dead_letters.put(item)           # park it for a human
        finally:
            q.task_done()
```

### Fan-out and fan-in in pipelines

```
reader ──▶ [q1] ──▶ 4 parsers ──▶ [q2] ──▶ 2 enrichers ──▶ [q3] ──▶ 1 writer
```

Each stage has its own queue and its own number of workers, chosen by where the bottleneck is. The slowest stage determines throughput (a bottleneck). Watch each queue's **length**: a persistently long queue marks the stage that's too slow.

### Competing consumers versus pub/sub

| | Competing consumers | Publish–subscribe |
|---|---|---|
| Each item goes to | **One** consumer | **Every** subscriber |
| Use for | Dividing work | Broadcasting events |
| Example | Job queue | Notifying email, inventory, analytics (observer pattern) |

### What the queue guarantees about fairness

`queue.Queue` wakes waiting consumers roughly in order, but no strict fairness is promised, and a fast consumer may take many items while a slow one takes few. That's *good*: **work stealing** naturally balances load, since a quick consumer returns for more sooner. Compare this with pre-assigning items round-robin, where one slow consumer would hold up its fixed share.

### Reading the diagram

Three consumers fan out from the queue and fan in to `results`. **Each item takes exactly one of the three paths through the middle of the picture.** Say what would happen to the result order if item 1 is slow and items 2 and 3 are quick.

### What an interviewer will push on

*"How do you scale a queue consumer?"* "Run several consumers on the same queue; each item goes to exactly one. I size the count from arrival rate and per-item service time, aiming at moderate utilisation. For CPU-bound Python I'd use processes; for I/O-bound work many threads or async tasks, with a cap on any shared downstream."

*"What about an item that always fails?"* "I catch errors per item, retry a limited number of times, then send it to a dead-letter queue, so a poison item can't kill every consumer or block the queue forever."

> **New words**
> - **Competing consumers:** several consumers sharing one queue, each item processed once.
> - **Fan-out / fan-in:** one source to many workers, many back to one.
> - **Poison pill (poison message):** an item that always makes a consumer fail.
> - **Dead-letter queue:** a place for items that couldn't be processed.
> - **Utilisation:** the fraction of time workers are busy.
> - **Work stealing:** idle workers taking work from others.

### Check yourself

**1. Arrival 250 items/s and each consumer does 100/s. How many consumers at minimum, and why add one more?**
At least 3 (250/100 = 2.5); a fourth leaves headroom so the queue doesn't grow in bursts.

**2. Why doesn't adding Python threads speed up CPU-bound consumers?**
The GIL lets only one thread run Python code at a time; use processes.

## 3
### Full: the producer is faster

What if items arrive faster than the consumers can process them? The caption: *"An unbounded queue hides the problem until memory runs out."* This is where producer–consumer designs usually go wrong.

### The unbounded queue

```python
q = queue.Queue()                 # maxsize=0 means UNBOUNDED
```

`put` never blocks, so the producer is **never slowed**. If the producer produces 1,000 items/s and the consumers handle 600/s, the queue gains 400 items every second:

```
time    queue length     memory (1 KB per item)
1 min        24,000           24 MB
1 hour    1,440,000         1.4 GB
6 hours   8,640,000         8.6 GB   ← the process is killed (out of memory)
```

Worse, there's a second hidden cost: **latency**. An item added now waits behind the 1.4 million already there: at 600/s that's `1,440,000 / 600 = 2,400 seconds`, **40 minutes** from submission to processing. The system looks healthy (no errors, consumers busy), but every answer is 40 minutes stale. By the time a result arrives, the user has gone, and the work is wasted.

### Little's law ties them together

For a stable queue: **average items waiting = arrival rate × average wait time** (`L = λ W`). If the wait is allowed to grow, so does the queue. The queue length is just the wait time seen from the side.

### Why a surge isn't always the cause

Overload comes from many directions:

- **A traffic spike** (a sale, a viral post)
- **A slow downstream** (the database is slow today, so each item takes 5× longer, which cuts consumer capacity by 80%)
- **A consumer crash or deploy** (fewer consumers)
- **A retry storm** (failures causing re-submissions, which add more load)
- **A bad batch** (one huge job producing a million items)

In each case the *capacity falls below demand* for some period. The queue is where the mismatch accumulates.

### What to expect from a bounded queue

```python
q = queue.Queue(maxsize=100)
```

Now `put` **blocks** when 100 items are waiting. The producer slows to the consumers' pace, and memory stays bounded. The caption's problem becomes visible and manageable instead of hidden. (Step 4 deals with *what to do* when the queue is full.)

### Choosing the size

How long should the queue be? A bounded queue has two jobs: **absorb bursts**, and **limit the delay** an item can suffer.

```
Max acceptable wait W = 2 seconds, consumers process μ = 600 items/s
Queue length L = μ × W = 600 × 2 = 1,200 items
```

A queue longer than that means items wait more than 2 s, which is probably useless. Alternatively, size it for the **burst** you want to absorb: if a burst of 5,000 items arrives in 1 second at a steady 600/s processing, you'd need room for `5,000 − 600 = 4,400`; decide whether to buffer or to shed.

Rules of thumb:

| Queue size | Behaviour |
|---|---|
| Too small (1–2) | Little burst absorption; the producer is slowed at every hiccup; but memory and latency are minimal |
| About right | Absorbs the typical burst; delay bounded |
| Huge / unbounded | Hides overload; unbounded memory and delay |

**A zero-length (rendezvous) queue**, such as an unbuffered Go channel or `SynchronousQueue` in Java, hands off directly: the producer waits for a consumer to be ready. Maximum back-pressure, no buffering.

### Detecting that it's happening

Watch these metrics for every queue:

- **Queue length** (and its trend: steadily rising means overload)
- **Age of the oldest item** (a measure of the delay users feel)
- **Enqueue rate and dequeue rate** (if enqueue > dequeue for long, you're losing)
- **Consumer utilisation** (all busy = saturated)
- **Time in queue** per item, as a histogram (p99)

Alert on **oldest item age** (a symptom users feel), not only on length.

### The "queue as a hiding place" anti-pattern

A queue between two stages is *not* a fix for a consumer that is permanently slower than the producer. It only **delays** the failure and makes it worse by making it invisible. If the average arrival rate exceeds the average service rate, no finite queue is enough; you must add capacity, slow the producer, or drop work.

```
average arrival < average service  → a queue just smooths bursts (good)
average arrival > average service  → the queue grows forever (bad): act on the rate, not the buffer
```

### In a real system: message brokers

Brokers (Kafka, SQS, RabbitMQ) are **durable, unbounded-ish queues on disk**, so memory isn't the limit, but the same law applies: **lag** (the number of unprocessed messages, or the age of the oldest) is the metric. A consumer group falling hours behind is the same bug at larger scale: a great deal of stale work. You'd set alerts on consumer lag and plan to scale consumers or shed load.

### Reading the diagram

The diagram still shows `producer`, `bounded queue`, three consumers and `results`. **The word "bounded" on the queue box is the lesson: the box has a limit, so the arrow into it can be pushed back.** Say how long an item waits when the queue holds 1,200 items and consumers process 600 items a second.

### What an interviewer will push on

*"Why is an unbounded queue dangerous?"* "If producers outpace consumers, it grows without limit: memory runs out, and in the meantime every item waits behind a huge backlog, so latency becomes unbounded and results are stale. It hides the overload instead of signalling it."

*"How do you size a queue?"* "From the delay I'm willing to accept, length equals processing rate times maximum wait, or from the burst I want to absorb. Anything longer just stores items that would be too late to be useful."

> **New words**
> - **Unbounded queue:** a queue with no size limit.
> - **Backlog:** items waiting to be processed.
> - **Little's law:** average queue length = arrival rate × average wait.
> - **Rendezvous (synchronous) queue:** a zero-capacity hand-off.
> - **Consumer lag:** how far behind consumers are.
> - **Oldest-item age:** the wait of the item at the head of the queue.

### Check yourself

**1. Arrivals 1,000/s, service 600/s: how fast does the queue grow?**
By 400 items per second.

**2. Why alert on oldest-item age and not only queue length?**
Age is the delay users actually feel, and length means different delays at different service rates.

## 4
### Backpressure: block, drop or refuse

When the queue is full, the system must decide **what to do with the next item**. The caption: *"A bounded queue slows the producer. Where you may not block, drop with a counter or reject the request."* The `changes` line reads `+ bounded capacity`. This is **backpressure**: pushing the consequences of overload back to the source, instead of absorbing it silently.

### The three options

| Policy | What happens to the new item | Good when | Cost |
|---|---|---|---|
| **Block** (default for `Queue.put`) | The producer waits until there's room | The producer *can* slow down (a batch job, an internal pipeline) | The producer thread is stuck: dangerous if it's a request handler or event loop |
| **Drop** | The item is discarded (newest, or oldest) | Data is replaceable or stale quickly (metrics, telemetry, logs, sensor readings) | Data loss: *must be counted and visible* |
| **Reject / refuse** | The producer is told "no" immediately | A caller can retry or fail over (an API: HTTP 429 or 503) | The caller must handle it |

### Block

```python
q.put(item)                          # waits indefinitely: be careful
q.put(item, timeout=2)               # waits up to 2 s, then raises queue.Full
```

Blocking is **natural back-pressure**: the producer slows to match the consumers, and the pressure travels *up the chain* (a slow stage makes the stage before it slow, and so on, back to the source). Good for batch work. Bad where blocking is not allowed: a UI thread, an async event loop (it freezes everything), or a request handler holding a user waiting.

### Drop (load shedding)

```python
try:
    q.put_nowait(item)
except queue.Full:
    dropped_counter.inc()            # ALWAYS count what you drop
```

Variants:

- **Drop newest** (the item that just arrived): simple; protects old work already invested in
- **Drop oldest** (evict the head to make room): good for **latest-value-wins** data like sensor readings, where a stale item is worthless
- **Drop by priority:** lowest-priority items first (the logging lesson's approach)
- **Sample:** keep 1 in N when overloaded

```python
def put_latest(q, item):
    while True:
        try:
            q.put_nowait(item); return
        except queue.Full:
            try:
                q.get_nowait()       # discard the oldest to make room
            except queue.Empty:
                pass
```

**Rule:** a silent drop is a bug. Count drops, expose the counter, and alert when it rises.

### Reject (refuse the request)

At the edge of a service, the best answer to overload is often to say **"not now"** quickly:

```python
@app.post("/orders")
def create_order(order):
    try:
        work_queue.put_nowait(order)
    except queue.Full:
        return Response(status=503, headers={"Retry-After": "2"})   # Service Unavailable / 429 Too Many Requests
    return Response(status=202)                                       # Accepted: will be processed
```

A fast rejection costs microseconds; accepting and then timing out costs resources *and* annoys the user later. The caller can retry with **exponential back-off and jitter**, try another instance, or tell the user. A rejected request is far better than an accepted one that is processed an hour later.

### Combining: a tiered approach

```
queue below 70% full  → accept everything
70–95%                → shed low-priority work (analytics, prefetch), accept important
above 95%             → reject new requests with 503 / 429
```

Many systems implement this as **adaptive load shedding**, sometimes with a priority per request.

### Backpressure across async boundaries

In `asyncio`, use `asyncio.Queue(maxsize=n)`: `await q.put(x)` suspends the producer *task* (not the thread) when full, applying backpressure without blocking the event loop. In Go, a send on a full buffered channel blocks that goroutine; `select` with a `default` case implements drop:

```go
select {
case jobs <- job:        // queued
default:
    dropped.Inc()        // full: drop (or return an error)
}
```

In reactive streams (Java Flow, RxJava) backpressure is part of the protocol: the consumer *requests* N items.

### Propagating pressure: the full chain

Backpressure works only if **every link** respects it. A common failure:

```
client ──▶ web handler ──▶ [unbounded in-memory list] ──▶ workers ──▶ database
```

The unbounded list swallows the pressure; the database saturates; memory grows. Bound **every** hand-off, and decide the policy at each: block, drop or reject. The edge (the first link a user touches) should usually **reject**; internal batch links usually **block**; lossy telemetry links **drop**.

### Choosing

| Situation | Policy |
|---|---|
| Internal batch pipeline | Block |
| Request handler (HTTP) | Reject with 503/429 and `Retry-After` |
| Telemetry, logs, metrics | Drop (oldest or lowest priority), count |
| Latest-value data (positions, prices) | Drop oldest |
| Must-not-lose work (payments) | Block upstream, or a durable queue on disk that has its own bounds; never silently drop |
| Event loop / UI | Never block; reject or drop |

### Closing the loop with the client

Rejection only helps if clients behave: they should **retry with back-off and jitter**, respect `Retry-After`, and have a **retry budget** (e.g. at most 10% extra traffic from retries) so they don't amplify the overload. A retry storm can turn a brief overload into an outage.

### Reading the diagram

The diagram is the same as before, but now the label `bounded queue` carries the story. **The arrow `p>q` is the one that changes: it blocks, discards or bounces.** Say which policy you'd choose for an HTTP handler, and which for a metrics thread.

### What an interviewer will push on

*"What happens when the queue is full?"* "I choose a policy deliberately: block the producer if it can slow down, drop with a counter for replaceable data, or reject the request with a 429 or 503 and a Retry-After when it's a user-facing call. A bounded queue turns overload into a visible signal instead of unbounded memory and delay."

*"Why is blocking the wrong choice in an async server?"* "A blocked event loop freezes every connection. I'd use an async queue where the put suspends only that task, or reject immediately."

> **New words**
> - **Backpressure:** pushing overload back toward the source.
> - **Load shedding:** deliberately refusing or dropping work.
> - **Reject (429 / 503):** tell the caller to back off or retry.
> - **`Retry-After`:** an HTTP header telling clients when to retry.
> - **Retry budget:** a cap on extra traffic caused by retries.
> - **Drop oldest / newest:** which item to discard when full.

### Check yourself

**1. For a metrics pipeline whose queue is full, what policy fits, and what must accompany it?**
Drop (oldest or lowest priority), and always count the drops.

**2. Why reject at the edge instead of accepting and timing out?**
A fast rejection costs almost nothing, whereas accepted work that times out wastes resources and fails the user later.

## 5
### Shutdown: finish what is queued

Starting a queue-based system is easy; **stopping it cleanly** is where the bugs hide. The caption: *"Stop accepting, close the queue or send one stop marker per consumer, then wait for them."* And the callout: *"Killing consumers first leaves items behind silently."*

### The wrong way

```python
# BAD shutdown
consumers_running = False          # consumers check this flag and exit
```

The consumers exit at once, possibly with items still in the queue. Those items are **never processed**: orders accepted and then forgotten, with no error. Likewise, calling `sys.exit()` while daemon threads are mid-item loses their work.

### The right order

1. **Stop accepting new work** (the producers stop, or the front door refuses with 503)
2. **Let consumers drain** what is already in the queue
3. **Tell consumers there's nothing more**, so they exit instead of waiting forever
4. **Wait for them** to finish (with a deadline)
5. **Clean up** (close connections, flush logs)

### Technique 1: sentinel ("poison pill") per consumer

Put a special marker in the queue, one per consumer. Because the queue is FIFO, the marker comes **after** all real items, and each consumer that receives it exits.

```python
STOP = object()

def worker():
    while True:
        item = q.get()
        if item is STOP:
            q.task_done()
            return                          # exit cleanly
        try:
            process(item)
        finally:
            q.task_done()

def shutdown(n_consumers, threads):
    for _ in range(n_consumers):
        q.put(STOP)                         # exactly one marker per consumer
    for t in threads:
        t.join(timeout=30)
```

Why **one per consumer**: each consumer takes one marker and exits; a single marker would stop only one consumer, leaving the others waiting forever on an empty queue. (An alternative: each consumer, on seeing the marker, **puts it back** for the next, so one marker suffices. It works but is easy to get wrong with several queues.)

### Technique 2: close the queue

Some queues support **closing**: Go channels (`close(ch)`), Java's none built-in, Python 3.13's `Queue.shutdown()`:

```go
close(jobs)                              // no more sends
for j := range jobs { handle(j) }        // the range loop drains remaining items, then ends
```

```python
q.shutdown()                             # Python 3.13+: put raises ShutDown; get drains then raises ShutDown
```

Receivers drain the remaining items, then see "closed", with no sentinel needed, and the intent is clear in the type. **Rule (Go): only the sender closes**, and never close twice or send after closing (it panics).

### Technique 3: `join()` and `task_done()`

`queue.Queue` tracks unfinished items: each `put` increments, each `task_done()` decrements. `q.join()` blocks until the count reaches zero, meaning **every item has been fully processed** (not just removed):

```python
def shutdown():
    stop_producers()
    q.join()                          # wait for all queued items to be handled
    for _ in consumers: q.put(STOP)   # then release the consumers
    for t in consumer_threads: t.join()
```

Call `task_done()` in a `finally`, once per `get()`, or `join()` hangs forever (a classic bug).

### Deadlines and abandonment

A graceful drain may take too long (a stuck consumer, a huge backlog). Set a **deadline**:

```python
deadline = time.monotonic() + 30
for t in threads:
    t.join(timeout=max(0, deadline - time.monotonic()))
leftover = q.qsize()
if leftover:
    log.error("shutdown with unprocessed items", count=leftover)
    persist_to_disk(drain(q))              # don't lose them silently: spill to a file or dead-letter store
```

Better than silently losing items is **saving** them for the next start, or logging exactly how many were abandoned.

### What about in-flight items?

Items a consumer has already taken (not in the queue) are the consumer's responsibility. Options on shutdown:

- **Finish them** (preferred: the sentinel/close approach lets each consumer finish its current item)
- **Abort them** cooperatively (a cancel flag; see the thread-pool lesson), then **requeue** them
- With a message broker: **don't acknowledge** until processing completes, so an item taken by a dying consumer is redelivered (at-least-once delivery), which means **consumers must be idempotent**

### Signals and process lifecycle

In production, shutdown starts with a signal (`SIGTERM` from Kubernetes or systemd, followed by `SIGKILL` after a grace period, often 30 s):

```python
import signal
def on_term(signum, frame):
    stop_event.set()          # tells producers/accept loop to stop
signal.signal(signal.SIGTERM, on_term)
# main thread: wait for stop_event, then run the ordered shutdown above within the grace period
```

Also stop **health checks / readiness** first, so the load balancer stops sending traffic, then drain.

### Multi-stage pipelines

Shut down **stage by stage, in order**, from upstream to downstream:

```
reader done → send STOPs to parsers → parsers drain, exit → send STOPs to enrichers → ... → writer flushes and closes
```

Each stage's STOPs go in only after the previous stage's workers have **all** finished, otherwise a downstream consumer may exit while an upstream one is still producing.

### Tests for shutdown

```python
def test_graceful_shutdown_processes_everything():
    handled = []
    pool = Pool(consumers=4, handler=handled.append)
    for i in range(1000):
        pool.submit(i)
    pool.shutdown(timeout=5)
    assert sorted(handled) == list(range(1000))      # nothing lost
    assert pool.alive_threads() == 0                  # nothing left running

def test_submit_after_shutdown_is_rejected():
    pool.shutdown()
    with pytest.raises(PoolClosed):
        pool.submit(1)
```

### Reading the diagram

The diagram is unchanged: `producer`, `bounded queue`, three consumers and `results`. **Shutdown walks the arrows from left to right: stop the first arrow, let the queue drain through the middle ones, then retire the consumers.** Say what would be left in the queue box if you stopped the consumers first.

### What an interviewer will push on

*"How do you shut down a consumer pool cleanly?"* "Stop accepting new work, let the queue drain, then tell each consumer to exit, with one stop marker per consumer or by closing the queue, and wait for them with a deadline. Stopping consumers first would leave queued items unprocessed without any error."

*"What does `task_done` and `join` do?"* "Each get is paired with a `task_done` once the item is fully handled, and `join` blocks until all queued items are done. I call `task_done` in a finally so a failure doesn't make join hang."

> **New words**
> - **Sentinel (poison pill):** a marker item that tells a consumer to stop.
> - **Draining:** processing remaining items before stopping.
> - **Graceful shutdown:** an orderly stop that saves in-flight work.
> - **Grace period:** time allowed between SIGTERM and a forced kill.
> - **At-least-once delivery:** items may be redelivered, so consumers must tolerate duplicates.
> - **Idempotent consumer:** processing the same item twice has the same effect as once.

### Check yourself

**1. Why one stop marker per consumer?**
Each consumer exits after taking one, so fewer markers would leave some consumers waiting forever.

**2. What is the correct order for shutdown?**
Stop producers, drain the queue, signal consumers to exit, wait for them, then clean up.

## 6
### Ownership: share by communicating

A quiet but powerful property of the queue pattern: **once an item is sent, the producer no longer touches it.** The caption: *"Once sent, the producer no longer touches the item. No lock is needed for it."* This is **ownership transfer**.

### The idea

At any moment, an item is owned by exactly one party: first the producer (who creates it), then the queue (while it waits), then one consumer (who processes it).

```
producer builds order ──▶ put(order) ──▶ [queue holds it] ──▶ consumer gets it ──▶ consumer owns it
   (owns it)             (ownership moves)                     (ownership moves)       (only it uses it)
```

Because only one thread touches the object at a time, **the object needs no lock of its own**, however complicated it is: a nested dictionary, a list of line items, a mutable class. The queue's internal lock provides the **happens-before edge** (from the memory lesson): everything the producer wrote to the object before `put` is visible to the consumer after `get`.

### The rule you must obey

> After `put(item)`, **do not read or write `item` again** in the producer.

```python
order = Order(...)
order.add_line("tea", 2)
q.put(order)
order.add_line("biscuit", 1)        # BUG: the consumer may be reading `order` right now
```

The last line is a data race: the producer is mutating an object the consumer may already be processing. The language won't stop you (Python, Java, Go all let you keep the reference). **Discipline** is required, or tooling: Rust's type system moves the value into the channel, and the compiler rejects any later use by the sender: *the borrow checker enforces ownership at compile time*. In other languages, the convention must be documented and reviewed.

### Making it safer

- **Send immutable messages:** frozen dataclasses, tuples, strings, protobuf messages. If nobody can change the object, ownership doesn't matter: both sides can hold it
- **Send a copy:** `q.put(copy.deepcopy(order))` (costly for big objects)
- **Set the producer's variable to `None`** after sending, to make accidental reuse crash early
- **Build in a function that returns** the item, so the producer's reference goes out of scope immediately:

```python
def make_job(): 
    job = Job(...)
    job.prepare()
    return job

q.put(make_job())               # no local name remains to misuse
```

### Go's slogan

> *Do not communicate by sharing memory; instead, share memory by communicating.*

Instead of several goroutines locking a shared structure, one goroutine **owns** the data and others send it requests over a channel:

```go
type req struct{ key string; reply chan string }

func owner(reqs <-chan req) {
    cache := map[string]string{}          // owned by this goroutine only
    for r := range reqs {
        r.reply <- cache[r.key]           // no mutex anywhere
    }
}
```

This is the **actor model** (Erlang, Akka): each actor has a mailbox (queue) and private state. The elevator lesson's per-car control loop is exactly this. The benefits: fewer locks, no deadlocks from lock cycles, easy reasoning ("only this loop touches that state").

### Costs and limits of ownership passing

| Cost | Explanation |
|---|---|
| **Latency** | A request/reply through a queue is slower (microseconds) than a mutex-protected access (tens of nanoseconds) |
| **A single owner is a bottleneck** | All operations serialise through one thread (but a mutex serialises too) |
| **Asynchrony** | You get answers later, via futures or reply channels |
| **Cycles of waiting** | Actor A waits for B's reply while B waits for A's: deadlock again (with queues instead of locks) |
| **Large objects** | Passing pointers is cheap, but then you must obey the ownership rule |
| **Copying** | Safe but expensive for big data |

### Request/reply and cancellation

```python
class Request:
    def __init__(self, key):
        self.key = key
        self.reply = queue.Queue(maxsize=1)    # private mailbox for the answer

def ask(owner_q, key, timeout=1.0):
    r = Request(key)
    owner_q.put(r)
    return r.reply.get(timeout=timeout)         # wait for the owner to answer
```

Always use a **timeout** on the reply, so a stuck owner can't hang its callers.

### Pipelines: ownership moves down the line

In a pipeline `parse → transform → write`, each stage receives an object, mutates it freely (it owns it), and passes it to the next. No locks within the stages; the queues are the only synchronisation. This is why pipeline designs are popular for stream processing: **parallelism without locks**.

### Mixing models

Real systems combine them: a few shared structures protected by locks (a configuration snapshot, a cache), and everything else flowing through queues. The question to ask for any object: **"who owns this right now?"** If the answer is "several threads, at the same time", it needs a lock or immutability; if "exactly one, and it changes hands through a queue", it needs nothing else.

### Reading the diagram

The picture shows one producer, the queue and three consumers. **The arrows are the ownership hand-offs: the producer's arrow ends the producer's claim, and each consumer arrow starts exactly one consumer's claim.** Say which thread owns an item while it sits inside the `bounded queue` box.

### What an interviewer will push on

*"Do the items in a queue need locks?"* "Not if ownership transfers cleanly: after put, the producer never touches the item, and after get only that consumer does, so exactly one thread accesses it at a time. The queue's internal synchronisation also gives the visibility guarantee. The discipline is not to keep using the object after sending it, or to send immutable data."

*"What does 'share memory by communicating' mean?"* "Instead of multiple threads locking shared data, one thread owns the data and others send it messages, as in Go channels or actors. It removes locks from the application logic, at the cost of message latency and the risk of waiting cycles."

> **New words**
> - **Ownership transfer:** handing an object to another thread and giving up access.
> - **Actor model:** each actor owns private state and communicates by messages.
> - **Mailbox:** the queue of messages an actor receives.
> - **Message:** an item passed between threads or actors.
> - **Borrow checker:** Rust's compile-time check on ownership.
> - **Request/reply:** a message carrying a place for the answer.

### Check yourself

**1. After `q.put(item)`, what must the producer not do?**
Read or modify the item, since the consumer now owns it.

**2. Why does Rust prevent this class of bug?**
Sending moves the value into the channel, and the compiler rejects any later use by the sender.

## 7
### Ordering: parallel consumers reorder

The last subtlety. A queue preserves order: items leave in the order they entered. But with **several consumers**, the *completion* order is not guaranteed. The caption: *"If order matters per key, give each key's items to the same consumer."*

### How order is lost

Three updates to the same customer's account, queued in order, and three consumers:

```
Queue: [ deposit 100 (U1) ] [ withdraw 150 (U2) ] [ deposit 50 (U3) ]    for account 7
C1 takes U1, C2 takes U2, C3 takes U3 at nearly the same moment.
```

Each consumer works for a different, unpredictable time. C2 might finish first: **withdraw 150 runs before deposit 100**, so the balance goes negative and the withdrawal is rejected, though the customer made the deposit first. The queue delivered them in order; the **processing** ran out of order.

```
Customer's intended order:  U1 → U2 → U3
Actual execution order:     U2 → U1 → U3   (depends on timing)
```

Also, **retries** reorder: if U1 fails and is requeued, U2 and U3 may run before it.

### When it matters and when it doesn't

| Items are... | Order needed? |
|---|---|
| Independent jobs (resize image 1, resize image 2) | No |
| Commutative updates (add 1 to a counter) | No |
| Updates to the **same entity** (an account, a document, a game) | **Yes, per entity** |
| A stream with global meaning (a log in time order) | Possibly, globally |
| Events for a state machine (created → paid → shipped) | Yes, per entity |

Most systems need **per-key** order (within one customer, one order, one device) but not **global** order between unrelated keys.

### The fix: route by key

Give all items with the same key to the **same consumer**, and each consumer processes its items **sequentially**:

```python
class KeyedPool:
    def __init__(self, n):
        self._queues = [queue.Queue(maxsize=100) for _ in range(n)]
        self._threads = [threading.Thread(target=self._run, args=(q,), daemon=True) for q in self._queues]
        for t in self._threads:
            t.start()

    def submit(self, key, item):
        idx = hash(key) % len(self._queues)            # same key → same queue → same consumer
        self._queues[idx].put(item)

    def _run(self, q):
        while True:
            item = q.get()
            handle(item)                               # one at a time, in order
            q.task_done()
```

Account 7's three updates all hash to, say, queue 2, which is drained by **one thread, one at a time, in order**. Different accounts hash to different queues and run in parallel. You get **parallelism across keys and order within a key**. A bonus: since only one consumer handles a key, you often **need no lock** on that entity's data (ownership again).

```
account 7  ──hash──▶ queue 2 ──▶ consumer 2   (U1, U2, U3 in order)
account 9  ──hash──▶ queue 0 ──▶ consumer 0   (in parallel with the above)
```

Python's `hash()` of strings is randomised per process, so use a **stable hash** (e.g. `zlib.crc32(key.encode())` or `hashlib`) if routing must survive restarts or be consistent across processes.

### Trade-offs

| Issue | Explanation |
|---|---|
| **Hot keys** | A single very busy key saturates its consumer while others idle; the limit of this approach |
| **Uneven distribution** | A poor hash puts several busy keys on one consumer |
| **Head-of-line blocking** | A slow item blocks the queued items behind it **for that key** (and for other keys sharing its queue) |
| **Rebalancing** | Changing the number of consumers changes `hash % n`, remapping keys; in-flight items may then be processed by two consumers; drain first or use consistent hashing |
| **Retries** | A failed item must be retried **before** later items for the same key, or order breaks: block the key's queue until the item succeeds or is dead-lettered |

### Ordering in a retry

```python
def handle_with_retry(item, attempts=3):
    for n in range(attempts):
        try:
            return handle(item)
        except Transient:
            time.sleep(backoff(n))        # sleep INSIDE the consumer: later items for this key wait
    dead_letter(item)                      # give up, then move on (and decide about later items)
```

Retrying *inside* the consumer preserves order; re-queueing at the back does not.

### The same design at system scale

The callout: *"The same design at system scale is a partitioned log with consumer groups."* That's **Kafka** (and Kinesis, Pulsar):

```
topic "orders" split into 6 partitions (each an ordered, append-only log)
producer: partition = hash(order_id) % 6        ← same key, same partition
consumer group "billing": 3 consumers; each owns 2 partitions exclusively
```

- Within a **partition**, order is strict
- Across partitions, none is promised
- Each partition is read by **at most one** consumer in a group (the same rule as above: one owner per key range)
- Adding consumers up to the partition count scales processing; beyond that extra consumers sit idle
- The consumer tracks an **offset** per partition and commits it after processing (at-least-once), so a crash replays recent items: **idempotent handlers** needed
- A hot key limits throughput to one partition's single consumer, the same hot-key issue

So the in-process `KeyedPool` is a miniature of Kafka's model. Knowing this makes the system-design and LLD answers consistent: *"partition by key to get per-key order with parallelism."*

### Other ordering tools

- **Sequence numbers:** stamp items with a per-key counter; the consumer detects gaps or out-of-order arrivals and **reorders** or rejects stale ones (`if item.seq <= last_seen: ignore`)
- **Version checks / optimistic concurrency:** apply an update only if the entity's version matches
- **Single consumer** when throughput allows: the simplest ordered design
- **Idempotency keys:** make reprocessing harmless

### Summary of the lesson

| Step | The point |
|---|---|
| Hand-off | A queue decouples producer and consumer speeds |
| Scale out | Competing consumers each take an item; size by rate |
| Full | Unbounded queues hide overload; bound them |
| Backpressure | Block, drop (count it) or reject, by situation |
| Shutdown | Stop intake, drain, stop consumers, wait |
| Ownership | After sending, don't touch it: no locks needed |
| Ordering | Parallel consumers reorder; partition by key |

### The whole answer, in one minute

> "A queue between producer and consumer decouples their speeds, absorbs bursts, and lets each side scale and fail independently. Several consumers drain it, each item going to exactly one, sized by arrival rate over service rate with headroom. The queue must be bounded: an unbounded one hides overload until memory runs out and makes every item wait behind a huge backlog. When full I choose backpressure deliberately: block an internal producer, reject a user request with a 429 or 503, or drop and count replaceable data. Shutdown means stop accepting, drain, send one stop marker per consumer or close the queue, then wait with a deadline; killing consumers first loses queued items silently. Items change hands, so after sending the producer never touches them and no lock is needed. And parallel consumers reorder work, so if order matters per key I route each key to the same consumer, which at system scale is a partitioned log with consumer groups."

### Reading the diagram

The full picture: `producer`, `bounded queue`, three consumers and `results`. **Keyed routing would split the single queue box into three, one per consumer, with the producer's arrow choosing by hash of the key.** Say which accounts' updates would stay in order under that change, and which could run in parallel.

### What an interviewer will push on

*"Multiple consumers process my events out of order. How do I keep per-customer order?"* "Partition by key: hash the customer id to pick a queue, with one consumer per queue processing sequentially. Different customers run in parallel and each customer's events stay in order. Retries must happen in place so they don't jump behind later events. It's the model of Kafka partitions and consumer groups."

*"What is the limitation?"* "A hot key limits throughput to one consumer, uneven hashing creates imbalance, a slow item blocks those behind it for that key, and changing the number of consumers remaps keys, so rebalancing needs care."

> **New words**
> - **Partition:** a subset of the stream, ordered internally.
> - **Consumer group:** consumers sharing a topic, each partition read by one of them.
> - **Offset:** a consumer's position in a partition.
> - **Head-of-line blocking:** a slow item holding up those behind it.
> - **Consistent hashing:** a mapping that remaps few keys when the number of nodes changes.
> - **Sequence number:** a per-key counter to detect reordering.
> - **Hot key:** a key with disproportionate traffic.

### Check yourself

**1. Why can three consumers process three queued updates for the same account out of order?**
Each takes one item and finishes after an unpredictable time, so completion order differs from queue order.

**2. How does keyed routing preserve per-key order and still use many consumers?**
The same key always goes to the same consumer, which processes its queue sequentially, while different keys run in parallel on other consumers.

**3. Why must a retry happen inside the consumer?**
Re-queueing would put the failed item behind later items for the same key, breaking order.
