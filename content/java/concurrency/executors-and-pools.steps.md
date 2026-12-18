## 1
### Submit: hand over work

Think of a **courier company's dispatch desk**. You don't hire a new rider for every parcel and fire them after the delivery. You keep a team of riders, drop parcels on the desk, and whichever rider is free picks the next one. You care about *what* needs delivering; the desk decides *who* does it and *when*. A Java **executor** is that desk: you hand over a task, and it decides which thread runs it.

The caption: *"The executor decides which thread runs it."* The picture shows one box: `tasks (arrive)`.

### Why not `new Thread` for every task

From the threads lesson: a platform thread costs ~1 MB of stack, 50–100 µs to create and microseconds per context switch. A service handling 5,000 requests a second that starts a thread per request burns CPU creating threads, risks `OutOfMemoryError: unable to create native thread` when load spikes, and has no limit on concurrency, so a spike can take the whole machine down. A **thread pool** creates N threads once and reuses them:

```
tasks ──▶ [ queue ] ──▶ worker-1 ─┐
                       worker-2 ─┼─ run tasks one after another, forever
                       worker-3 ─┘
```

Benefits: no per-task creation cost, a **hard cap on concurrency**, a place to queue and measure work, and one place to shut down.

### The Executor framework

```java
ExecutorService pool = Executors.newFixedThreadPool(8);

pool.execute(() -> sendEmail(user));                        // Runnable: fire and forget
Future<Invoice> f = pool.submit(() -> buildInvoice(id));   // Callable: returns a result
Invoice inv = f.get(2, TimeUnit.SECONDS);                  // wait with a timeout; throws ExecutionException if the task threw

List<Callable<Quote>> calls = List.of(() -> quote("A"), () -> quote("B"), () -> quote("C"));
List<Future<Quote>> all = pool.invokeAll(calls, 3, TimeUnit.SECONDS);   // run all, wait for all (or timeout)
Quote fastest = pool.invokeAny(calls);                                  // first to succeed wins; others cancelled
```

Interfaces: `Executor` (run this), `ExecutorService` (plus lifecycle and futures), `ScheduledExecutorService` (delays and periodic tasks). Use the `Callable` form so exceptions aren't silently lost: an exception inside `execute(Runnable)` kills the worker thread (the pool replaces it) and only prints a stack trace, whereas `submit` stores it in the `Future`.

### How `ThreadPoolExecutor` really works

The factory methods (`Executors.newFixedThreadPool`...) hide a class with five important settings:

```java
new ThreadPoolExecutor(
    corePoolSize,            // threads kept alive even when idle
    maximumPoolSize,         // upper bound when the queue is full
    keepAliveTime, unit,     // how long extra (non-core) threads may idle before dying
    workQueue,               // where waiting tasks sit
    threadFactory,           // names threads, sets daemon flag, handler
    rejectionHandler);       // what to do when saturated (step 3)
```

The **submission algorithm** (this order surprises people):

1. If fewer than `corePoolSize` threads are running → **start a new thread** for the task (even if others are idle)
2. Else try to **put the task in the queue**
3. If the queue is **full** and fewer than `maximumPoolSize` threads exist → **start an extra thread**
4. If the queue is full and the pool is at maximum → **reject** the task

Notice: extra threads beyond core are created only **when the queue is full**. With an *unbounded* queue the queue is never full, so `maximumPoolSize` has no effect at all.

### The built-in factories and their traps

| Factory | Settings | Trap |
|---|---|---|
| `newFixedThreadPool(n)` | core = max = n, **unbounded** `LinkedBlockingQueue` | Queue grows without limit under overload → memory exhaustion and huge latency |
| `newCachedThreadPool()` | core 0, max = `Integer.MAX_VALUE`, `SynchronousQueue` | A burst creates thousands of threads → crash |
| `newSingleThreadExecutor()` | one thread, unbounded queue | Same unbounded queue; useful for ordering |
| `newScheduledThreadPool(n)` | for delayed/periodic | A task that throws cancels all future runs of a periodic task |
| `newWorkStealingPool()` | `ForkJoinPool` | Daemon threads; different semantics |
| `newVirtualThreadPerTaskExecutor()` | one virtual thread per task (Java 21) | Needs a limit on downstream resources (later lesson) |

Effective Java and the Alibaba coding guidelines alike say: **don't use `Executors.newFixedThreadPool` or `newCachedThreadPool` in production**; build a `ThreadPoolExecutor` with a **bounded queue** and an explicit rejection policy.

### Sizing a pool

The right size depends on what tasks *do*:

| Work type | Rule of thumb | Example |
|---|---|---|
| **CPU-bound** (hashing, compression, parsing) | threads ≈ number of cores (or cores + 1) | 8 cores → 8–9 threads; more just adds context switching |
| **I/O-bound** (database, HTTP calls) | threads ≈ cores × (1 + wait time ÷ compute time) | 8 cores, 90 ms waiting, 10 ms computing: 8 × (1 + 9) = **80 threads** |

Brian Goetz's formula: `N_threads = N_cores × U_cpu × (1 + W/C)`, where U is the target CPU utilisation (0–1), W is wait time and C is compute time per task.

Worked example: tasks spend 200 ms waiting on a payment API and 20 ms on CPU; the machine has 4 cores and you want ~80% utilisation: `4 × 0.8 × (1 + 200/20) = 3.2 × 11 ≈ 35` threads.

But also check the **downstream limit**: if the database allows 20 connections, 80 threads just wait for connections. The pool size must respect the scarcest resource (connection pool size, API rate limit, memory per task). And measure: formulas give a starting point, load tests give the answer.

**Separate pools for separate workloads** (the **bulkhead** pattern): a slow reporting task must not starve checkout. Give each dependency its own bounded pool, as ships have watertight compartments, so one failing dependency can't consume every thread.

### Naming and observability

```java
ThreadFactory tf = new ThreadFactoryBuilder().setNameFormat("invoice-%d").setDaemon(false)
        .setUncaughtExceptionHandler((t, e) -> log.error("{} died", t.getName(), e)).build();   // Guava; or write your own
```

Name every pool: thread dumps showing `pool-3-thread-7` are useless; `invoice-7` tells you who is stuck. Export metrics: `getActiveCount()`, `getPoolSize()`, `getQueue().size()`, `getCompletedTaskCount()`, and rejection counts (Micrometer's `ExecutorServiceMetrics` does it).

### Reading the diagram

One box: `tasks (arrive)`. **Tasks arrive at whatever rate the world sends them, not at the rate your pool can serve; the boxes that follow decide what happens when arrival exceeds capacity.** Say which of the four submission steps fires when core threads are busy and the queue has room.

### What an interviewer will push on

*"Why use a thread pool?"* "To reuse threads instead of paying creation and memory costs per task and, more importantly, to cap concurrency, giving a place to queue, measure and shut down work, so load spikes don't exhaust the machine."

*"How do you size a thread pool?"* "CPU-bound work gets about one thread per core; I/O-bound work gets cores times one plus wait over compute time, capped by the scarcest downstream resource such as the connection pool, and I validate with load tests. I use separate bounded pools per workload so one slow dependency can't take every thread."

> **New words**
> - **Executor:** an object that runs submitted tasks.
> - **Thread pool:** a set of reusable worker threads.
> - **`Callable` / `Future`:** a task returning a result / its handle.
> - **Core / maximum pool size:** the baseline / ceiling thread counts.
> - **Work queue:** where tasks wait for a free thread.
> - **Bulkhead:** isolating resources so failures don't spread.
> - **`ThreadFactory`:** creates and names pool threads.
> - **CPU-bound / I/O-bound:** limited by computation / by waiting.

### Check yourself

**1. With an unbounded queue, what does `maximumPoolSize` do?**
Nothing: extra threads are only created when the queue is full, which never happens.

**2. Compute a pool size for 4 cores, 100 ms wait, 10 ms CPU, 100% target utilisation.**
`4 × (1 + 100/10) = 44` threads.

## 2
### Queue: the waiting room

The caption: *"A short queue absorbs bursts; a long one hides overload."* The picture adds `queue (bounded)` and `pool (N threads)`: `tasks → queue → pool`.

### Why a queue at all

Arrival is bursty: 200 requests in one second, then 20 the next. A small queue lets the pool smooth the burst without extra threads. If a pool handles 100 tasks/second and 150 arrive in one second then 50 in the next, a queue of 50 absorbs the extra and everything completes within about 1.5 seconds. That's useful buffering.

### The danger: a long queue hides overload

Now suppose the *average* arrival rate exceeds capacity: tasks arrive at 150/s, the pool serves 100/s. The backlog grows by **50 tasks every second**. With an unbounded queue:

```
after 10 s:   500 waiting   → new task waits 5 s
after 60 s:  3,000 waiting  → waits 30 s
after 10 min: 30,000 waiting → waits 5 min, and memory fills
```

By the time a task finally runs, the caller (a user, an upstream service with a 2-second timeout) gave up long ago, so the work is **wasted** and still consumes capacity, which worsens the backlog: a **metastable failure**. Nothing looks "broken": no errors, CPU pinned, latency climbing silently to minutes, until the heap is exhausted and the process dies, taking *everything* with it. This is **Little's Law** at work: `waiting = arrival rate × time in system`; a long queue *means* long waits.

```
Little's Law:  L = λ × W
L = average number in the system, λ = arrival rate, W = average time each spends in it
100 tasks/s arriving and a typical wait of 2 s → about 200 tasks in the system at any time
```

### Bounded queue: a deliberate limit

Choose a queue length from the **latency you can tolerate**:

```
max useful queue length ≈ throughput × acceptable wait
e.g. 100 tasks/s × 0.5 s of acceptable queueing = 50 slots
```

```java
ThreadPoolExecutor pool = new ThreadPoolExecutor(
    8, 8, 0L, TimeUnit.MILLISECONDS,
    new ArrayBlockingQueue<>(50),                          // bounded: at most 50 waiting
    namedThreadFactory("invoice"),
    new ThreadPoolExecutor.CallerRunsPolicy());            // what happens beyond that (step 3)
```

Beyond 8 running + 50 queued, new tasks get a **fast, explicit answer** (reject or slow the caller) instead of a slow, silent one. Short queues keep latency predictable and memory bounded.

### Queue types

| Queue | Behaviour | Use |
|---|---|---|
| `ArrayBlockingQueue(n)` | Bounded, array-backed, single lock | Default for a bounded pool |
| `LinkedBlockingQueue(n)` | Optionally bounded (**unbounded if no size**), separate head/tail locks | The `Executors` default: **unbounded**, so set a capacity |
| `SynchronousQueue` | **Zero capacity**: a task is handed straight to a waiting thread or refused | `newCachedThreadPool`: forces new threads, risk of too many |
| `PriorityBlockingQueue` | Unbounded, ordered by priority | Priority tasks (careful: unbounded, and low priority may starve) |
| `DelayQueue` | Elements available after a delay | Scheduling |
| `LinkedTransferQueue` | Hand-off with optional waiting | Low-latency exchange |

### Queue length versus threads: the trade-off

| | Large queue, few threads | Small queue, more threads |
|---|---|---|
| Throughput under CPU-bound load | Good (less context switching) | Slightly worse |
| Latency under burst | Higher (waiting) | Lower |
| Memory | More tasks buffered | More stacks |
| Overload behaviour | Hides it, then fails badly | Fails fast |

For I/O-bound work, prefer a modest queue and the thread count from the formula; for CPU-bound, cores-many threads and a short queue.

### Fairness and ordering

A FIFO queue is fair but a slow task at the head delays everyone (**head-of-line blocking**). Mitigations: separate pools or queues per tenant/priority/task class, timeouts per task, and work stealing for uneven splits (`ForkJoinPool`). A single-thread executor guarantees order for related tasks (e.g. all updates for one account), and can be sharded: `executors[accountId % N]` preserves per-key order while running keys in parallel.

### Deadlines travel with the task

A queued task should know when it stops being worth doing:

```java
record Job(Runnable work, Instant deadline) implements Runnable {
    public void run() {
        if (Instant.now().isAfter(deadline)) { metrics.counter("job.expired").increment(); return; }   // drop stale work
        work.run();
    }
}
```

Skipping expired work at dequeue time prevents the death spiral where a recovering system spends all its capacity on requests nobody is waiting for. (Same idea as `Future.cancel`, HTTP timeouts and *load shedding*.)

### Observing the queue

The most important graph for any pool: **queue length over time**, plus **time spent waiting** (enqueue timestamp vs start). A queue that's usually near empty with spikes is healthy; one that sits near full means you are saturated: add capacity, reduce work or shed load. Alert on queue wait time, not CPU alone.

### Backpressure up the chain

A bounded queue is the first link in **backpressure**: when a stage is full, it pushes back on the stage before it (a blocking `put`, a rejected submission, HTTP 429/503 to the client) instead of buffering infinitely. Every stage in a pipeline needs a bounded buffer and a policy, or the overload simply moves to the next unbounded buffer. Reactive libraries (Reactor, RxJava, Flow API) formalise this with request(n) demand signalling.

### Reading the diagram

Three boxes: `tasks (arrive)`, `queue (bounded)` and `pool (N threads)`. **The queue is the narrow waiting room between the street and the workers: its size decides how much burst it absorbs and how long a task may wait before it's worthless.** Say how long a task at the back of a 50-slot queue waits when the pool serves 100 tasks a second.

### What an interviewer will push on

*"Bounded or unbounded queue?"* "Bounded. Unbounded queues turn overload into growing latency and eventually memory exhaustion, and tasks run long after the caller gave up. A queue sized as throughput times tolerable wait absorbs bursts while overload becomes a fast, visible rejection."

*"What is Little's Law and how does it relate?"* "L equals arrival rate times time in system. If tasks arrive faster than capacity the number waiting grows without bound, so waiting time grows with it; the queue length is literally the latency you've signed up for."

> **New words**
> - **Backlog:** tasks waiting to be processed.
> - **Little's Law:** L = λ × W.
> - **Metastable failure:** a self-sustaining overload state.
> - **Head-of-line blocking:** a slow item delaying those behind it.
> - **Backpressure:** pushing overload upstream instead of buffering.
> - **Load shedding:** dropping work to protect the system.
> - **`SynchronousQueue`:** a queue with no storage, handing tasks directly.
> - **Work stealing:** idle threads taking tasks from busy ones.

### Check yourself

**1. Why is a long queue bad when arrivals exceed capacity?**
The backlog and waiting time grow without bound, tasks run after callers gave up, and memory eventually runs out.

**2. How long does the last of 50 queued tasks wait at 100 tasks/s?**
About 0.5 seconds.

## 3
### Full: say no early

What to do when there is no room left. The caption: *"Rejecting is better than answering after the caller gave up."* The picture's last box: `reject (when full)`.

### The decision

The pool's threads are busy and the queue is full. A new task arrives. Something must give:

1. **Make the caller wait** (blocking, slowing the producer)
2. **Run it in the caller's thread** (also slows the producer)
3. **Drop it** (some or all)
4. **Fail it explicitly** (tell the caller, so it can retry elsewhere or surface an error)

`ThreadPoolExecutor` makes this a pluggable **`RejectedExecutionHandler`**:

| Policy | What it does | Good for |
|---|---|---|
| `AbortPolicy` (default) | Throws `RejectedExecutionException` | **Most services**: the caller learns immediately and can return 503 or fall back |
| `CallerRunsPolicy` | The submitting thread runs the task itself | Natural **backpressure**: the producer is busy executing, so it stops producing; good for internal batch pipelines |
| `DiscardPolicy` | Silently drops the task | Almost never: silent data loss |
| `DiscardOldestPolicy` | Drops the oldest queued task, retries the new one | Latest-wins workloads (e.g. UI refresh, sensor readings) |
| Custom handler | Log, count, persist to a retry queue, block with timeout | Anything specific |

```java
RejectedExecutionHandler rejectAndCount = (task, executor) -> {
    metrics.counter("pool.rejected", "pool", "invoice").increment();
    throw new RejectedExecutionException("invoice pool saturated: active=" + executor.getActiveCount()
            + " queue=" + executor.getQueue().size());
};
```

### Why rejecting early beats accepting late

Imagine a checkout service with a 2-second client timeout and 100 requests/s capacity, receiving 300/s.

**Accept everything:** queue grows by 200/s. After 10 s the wait is 20 s; *every* request finishes after the client has given up. Result: **0% useful responses**, while the server stays 100% busy. All capacity is spent on dead work (the retries from impatient clients add even more load).

**Reject when full (queue sized for ~0.5 s):** about 100/s are served in time (200/s get an immediate 503). Result: **100 useful responses per second**, and the 200 rejected callers learn instantly and can retry later, use a cache, or show a friendly message.

```
accept all:   goodput → 0       (everyone times out)
reject early: goodput = capacity (a third succeed fast, the rest fail fast)
```

A fast "no" is **kinder** than a slow "maybe": the client's timeout and retry policy can act, and the service survives to serve others. This is **load shedding**, and the principle behind HTTP 429/503 with `Retry-After`, circuit breakers and rate limiters.

### Shed the right load

Not all work is equal. Policies for what to drop:

- **By priority:** keep health checks, payments and logins; shed analytics and prefetch first (separate pools or priority queues)
- **By age:** drop requests that already exceeded their deadline (LIFO or *adaptive LIFO* serves newest first, because the oldest are most likely abandoned)
- **By cost:** reject expensive operations first under load
- **By tenant:** per-customer quotas so one noisy tenant can't fill the queue
- **By dependency health:** if the downstream is failing, fail fast (circuit breaker) instead of queueing doomed calls

### Where to return the error

The `RejectedExecutionException` is thrown on the *submitting* thread. Translate it at the boundary:

```java
try {
    return CompletableFuture.supplyAsync(() -> generate(report), reportPool);
} catch (RejectedExecutionException e) {
    throw new ServiceBusyException("reports are busy, retry shortly", e);      // → HTTP 503 + Retry-After: 5
}
```

The client sees a clear, retryable signal; the logs show the rejection count, which is itself a capacity metric: **rejections are data**, an input to autoscaling and capacity planning.

### CallerRunsPolicy: use with care

Running the task on the submitting thread slows the producer and avoids dropping work; it suits batch pipelines where the producer is a loop you control. In a web server the "caller" is a request thread or the event loop: running a 3-second task on a Netty event-loop thread freezes all connections handled by that loop. Also the caller's context (security, transaction) differs from the pool's. And since the producer stops accepting new input while it runs the task, ensure that's what you want.

### Graceful shutdown

When the process is told to stop (a deploy, autoscale-in):

```java
pool.shutdown();                                         // 1. no new tasks (further submits are REJECTED by the pool)
if (!pool.awaitTermination(25, TimeUnit.SECONDS)) {     // 2. wait for queued and running tasks, within Kubernetes' grace period
    var pending = pool.shutdownNow();                    // 3. interrupt workers, get the tasks that never started
    log.warn("abandoned {} queued tasks", pending.size());   // 4. persist or log them: don't lose silently
}
```

Order matters in a service: stop accepting new requests (readiness probe fails, load balancer drains), stop pollers and consumers, **then** shut the pools down, finally close databases and clients.

### Tune with evidence

Load-test to find saturation, then record:

| Metric | Reads as |
|---|---|
| Active threads ÷ pool size | Utilisation; stuck at 100% means saturated |
| Queue length and wait time | Backlog; the earliest warning sign |
| Rejections per second | Overload actually shedding |
| Task duration (p50/p99) | A slow dependency, or one fat task |
| Completed tasks per second | Throughput |
| Downstream pool waits | The true bottleneck, often not your pool |

Typical decision: rising queue time with idle CPU means I/O-bound (consider more threads or virtual threads); rising queue time with CPU at 100% means you need more cores or less work, not more threads.

### The whole answer, in one minute

> "An executor decouples submitting work from running it, so a fixed set of reusable threads serves many tasks. I build `ThreadPoolExecutor` explicitly rather than using the `Executors` factories: pool size from the workload, roughly cores for CPU-bound and cores times one plus wait over compute for I/O-bound, capped by the scarcest downstream resource, with separate bounded pools per dependency as bulkheads. The queue is bounded, sized as throughput times tolerable wait, because by Little's Law an unbounded queue just converts overload into minutes of latency and memory exhaustion while callers have already timed out. When full I reject early with a clear signal, like a 503 with Retry-After, shedding low-priority or stale work first, because a fast no preserves useful throughput. I name threads, export queue and rejection metrics, and shut pools down gracefully with a deadline."

### Reading the diagram

Four boxes: `tasks (arrive)`, `queue (bounded)`, `pool (N threads)` and `reject (when full)`. **The reject box is a first-class path, not an error: it's where excess load leaves the system cleanly instead of piling up inside it.** Say which rejection policy suits a web endpoint and why `DiscardPolicy` almost never does.

### What an interviewer will push on

*"What happens when the pool and queue are both full?"* "The rejection handler runs: by default `AbortPolicy` throws `RejectedExecutionException`. I usually keep that and translate it to a 503 with Retry-After, or use `CallerRunsPolicy` in internal pipelines for backpressure. I avoid silent discard."

*"Why is failing fast better than queueing?"* "Callers have timeouts; work that finishes after the caller gave up is wasted capacity and drives a death spiral. Rejecting early keeps goodput at capacity and lets clients retry or degrade."

> **New words**
> - **`RejectedExecutionHandler`:** the policy when a task can't be accepted.
> - **`CallerRunsPolicy`:** the submitter runs the task.
> - **Load shedding:** deliberately dropping work to stay healthy.
> - **Goodput:** useful work completed per second.
> - **Adaptive LIFO:** serving newest requests first under overload.
> - **Circuit breaker:** stops calling a failing dependency.
> - **`Retry-After`:** HTTP header telling clients when to retry.
> - **Grace period:** time allowed to shut down cleanly.

### Check yourself

**1. Which handler throws an exception to the submitter?**
`AbortPolicy`, the default.

**2. Why can accepting every request yield zero successful responses?**
Waiting times exceed client timeouts, so every response arrives after the client has given up.
