## 1
### Why pool: a thread per request

Think of a wedding caterer in Hyderabad who hires a fresh cook for every plate ordered, trains them for an hour, lets them cook one plate, then sends them home. When three hundred plates arrive at once, the caterer hires three hundred cooks, the kitchen has no room to move, and the stoves are overbooked. A sensible caterer keeps a **fixed crew of twelve cooks** and a **board of pending orders**; each cook finishes a plate and glances at the board for the next.

That crew is a **thread pool**. The caption: *"Creating threads costs time and memory, and unlimited creation takes the process down under load."* The picture shows only `submit` and `worker`: a caller and a single thread made for it.

### The naive version

```python
def handle(request):
    t = threading.Thread(target=process, args=(request,))
    t.start()                                  # a new thread for every request
```

Simple, and it works at small scale. Three costs appear as load grows.

### Cost 1: creation time

Starting an operating-system thread involves allocating a stack, registering it with the scheduler and, on first run, warming caches. Typically **50 to 100 microseconds** on Linux. If handling a request takes 200 microseconds, a third of the time goes on creating the thread.

### Cost 2: memory

Each thread reserves a **stack**: 8 MB of address space by default on Linux (about 1 MB on Windows, 512 KB to 1 MB for Java's default), and touches at least a few tens of kilobytes at once. Kernel structures add more.

```
10,000 threads × 1 MB stack ≈ 10 GB of address space reserved
physical use maybe 10,000 × ~100 KB ≈ 1 GB, plus kernel and allocator overhead
```

### Cost 3: scheduling and contention

With far more runnable threads than cores, the scheduler spends its time switching (several microseconds each), caches are cold on every switch, and any shared lock sees heavy contention. Throughput does not scale with thread count; past a point it **falls**.

```
Threads →        8       64      512     4,096
Throughput  →  50k/s    62k/s   48k/s     11k/s      (illustrative: rises, then collapses)
```

### Cost 4: no limit means no protection

The worst problem is the lack of a ceiling. A traffic spike, or a slow dependency that makes each request take 30 s instead of 30 ms, means threads accumulate:

```
arrival 1,000/s × 30 s each = 30,000 simultaneous threads → out of memory → the process is killed
```

An **unbounded** resource is a denial-of-service bug waiting for the right day. Everything else in this lesson follows from bounding it.

### What a pool does instead

1. Creates a **fixed number of workers** once (or grows between a min and max)
2. Keeps them alive between tasks, so creation cost is paid once
3. Puts submitted work on a **queue**; idle workers take the next task
4. Bounds the number of threads (and ideally the queue), so overload is visible and handled

```python
from concurrent.futures import ThreadPoolExecutor

pool = ThreadPoolExecutor(max_workers=16)
future = pool.submit(process, request)         # returns at once with a Future
```

### Worth measuring: creation versus reuse

```python
import threading, time
def work(): pass

t0 = time.perf_counter()
for _ in range(10_000):
    t = threading.Thread(target=work); t.start(); t.join()
print("new thread each time:", time.perf_counter() - t0)

from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(8) as pool:
    t0 = time.perf_counter()
    list(pool.map(lambda _: work(), range(10_000)))
    print("pool:", time.perf_counter() - t0)
```

On typical hardware the pool version is several times faster for tiny tasks; for long tasks creation cost is irrelevant and the real benefit is the **bound**.

### Modern alternatives to know

| Model | Idea |
|---|---|
| **Thread per request** (virtual/green threads) | Java 21 virtual threads, Go goroutines, Erlang processes: tiny user-space threads (a few KB), so a per-task thread is affordable. You may still need a **semaphore** to limit load on downstreams |
| **Event loop** (async) | A few threads serve thousands of waiting tasks (next lessons) |
| **Pool of OS threads** | The classic; still the right tool for blocking calls and CPU work |

Even with virtual threads the lesson stands: *bound concurrency to what the downstream can take.*

### Reading the diagram

Two boxes: `submit` and `worker`, with no arrow between them. **A new worker would appear for every submit; the next step puts a queue between them and fixes the number of workers.** Say what happens to the memory line in the table above when 30,000 requests are alive at once.

### What an interviewer will push on

*"Why use a thread pool instead of a new thread per task?"* "Threads are expensive to create and hold memory for stacks; many runnable threads waste time context-switching; and an unbounded count can exhaust memory under load. A pool reuses a fixed set of threads and puts excess work in a queue, so resource use is bounded and predictable."

> **New words**
> - **Thread pool:** a fixed group of reusable worker threads.
> - **Executor:** the API object that runs submitted tasks (`ThreadPoolExecutor`).
> - **Stack:** the memory a thread reserves for its calls.
> - **Context switch:** the scheduler moving the CPU to another thread.
> - **Virtual thread / goroutine:** a lightweight thread managed by the runtime.
> - **Unbounded:** having no limit.

### Check yourself

**1. Name two costs of creating a thread per request.**
Creation time (tens of microseconds) and memory for each stack (also scheduling overhead and no upper bound).

**2. Why can adding threads reduce throughput?**
Past the cores available, extra threads add context switches and lock contention without extra computing.

## 2
### Pool: reuse a fixed set

The structure. The caption: *"Tasks wait in a queue; workers take the next one."* The `changes` line reads `+ bounded workers and queue`. The picture now has `submit`, `task queue` and three `worker` boxes (`c>q`, `q>w1`, `q>w2`, `q>w3`).

### How it works

```
caller ── submit(task) ──▶ [ task queue ] ──▶ worker 1 ┐
                                          ├─▶ worker 2 ├ each loops: take a task, run it, repeat
                                          └─▶ worker 3 ┘
```

It's the producer–consumer pattern from the previous lesson, with tasks as items. A worker's loop:

```python
def worker_loop(task_queue):
    while True:
        task = task_queue.get()           # waits when empty
        if task is STOP:
            return
        try:
            task.run()
        except Exception as e:
            task.fail(e)                  # report the failure, keep the worker alive
```

### A small pool, from scratch

```python
import queue, threading
from concurrent.futures import Future

class SimplePool:
    _STOP = object()

    def __init__(self, workers, queue_size=100):
        self._tasks = queue.Queue(maxsize=queue_size)
        self._threads = [threading.Thread(target=self._run, daemon=True) for _ in range(workers)]
        for t in self._threads:
            t.start()

    def submit(self, fn, *args):
        fut = Future()
        self._tasks.put((fut, fn, args))          # may block when the queue is full
        return fut

    def _run(self):
        while True:
            item = self._tasks.get()
            if item is self._STOP:
                return
            fut, fn, args = item
            if not fut.set_running_or_notify_cancel():
                continue                           # the caller cancelled it
            try:
                fut.set_result(fn(*args))
            except BaseException as e:
                fut.set_exception(e)

    def shutdown(self):
        for _ in self._threads:
            self._tasks.put(self._STOP)            # one stop marker per worker
        for t in self._threads:
            t.join()
```

Compare with the real `ThreadPoolExecutor`: the same structure plus lazy worker start, naming, idle reuse and `initializer` hooks.

### The three knobs

| Knob | Meaning | Effect |
|---|---|---|
| **Core (minimum) workers** | Threads kept even when idle | Fast response to the first tasks |
| **Maximum workers** | Upper bound | Caps memory and parallelism |
| **Queue capacity** | How many tasks may wait | Absorbs bursts; bounds delay |

Java's `ThreadPoolExecutor` makes the rule explicit (and surprising):

1. If fewer than `corePoolSize` threads exist, **start a new thread** for the task
2. Else, try to **put the task in the queue**
3. Only if the queue is **full**, start threads up to `maximumPoolSize`
4. If those are also exhausted, apply the **rejection policy** (step 5)

A common surprise: with an **unbounded** queue, step 3 never happens, so the pool **never grows beyond core size**, and `maximumPoolSize` is meaningless. Python's `ThreadPoolExecutor` has just `max_workers` and an unbounded internal queue, so *bounding the queue is your job* (use a semaphore around `submit`, or a bounded work queue of your own).

### Fixed, cached and work-stealing pools

| Pool kind | Behaviour | Use for |
|---|---|---|
| **Fixed** | N workers, queue | Predictable load; most services |
| **Cached** (unbounded growth, idle threads expire) | New thread if none idle | Short-lived bursts of quick tasks; **dangerous** without a limit |
| **Scheduled** | Tasks run after a delay or periodically | Timers, retries, cron-like jobs |
| **Work-stealing** (`ForkJoinPool`, Go scheduler) | Each worker has its own deque; idle workers take from others | Divide-and-conquer, many small tasks |
| **Single-thread** | One worker, queue | Serialising access to a resource without locks (ownership) |

### Worker lifecycle details

- **Reuse of thread-local state:** a worker may carry state from the previous task (thread-locals, a database session). Clear it after each task, or you'll leak data between requests, a real security bug
- **Names:** give threads meaningful names (`orders-worker-3`) so thread dumps are readable
- **Uncaught exceptions:** catch per task; one failing task must not kill the worker (or silently disappear, step 4)
- **Daemon vs non-daemon:** non-daemon threads keep the process alive until shutdown; daemon threads die abruptly with the process
- **Shutdown:** `shutdown(wait=True)` stops accepting tasks and finishes queued ones (as in the producer-consumer lesson); `shutdown_now`/cancel pending tasks if you must stop quickly

### Observing a pool

Export these as metrics, with alerts:

| Metric | Meaning |
|---|---|
| Active workers / pool size | Utilisation |
| Queue length and oldest task age | Backlog and delay |
| Task wait time (queued → started) and run time | Where time goes |
| Rejected tasks | Overload |
| Completed tasks per second | Throughput |

The most useful graph: **queue wait time**. If tasks wait 2 s before starting, users feel it however fast the work itself is.

### Reading the diagram

`submit` points at the `task queue` (`c>q`), which feeds three workers (`q>w1`, `q>w2`, `q>w3`). **The number of worker boxes is the ceiling on parallelism; the queue box is the buffer for everything else.** Say what a fourth simultaneous task does in this picture.

### What an interviewer will push on

*"How does a thread pool work?"* "A fixed set of worker threads loop taking tasks from a shared queue. Submitting a task puts it on the queue and returns a future; an idle worker picks it up. The pool size bounds parallelism, and a bounded queue bounds waiting. It's producer–consumer with tasks as the items."

*"What are the pool's tuning parameters, and a common mistake?"* "Core and maximum workers, queue capacity and rejection policy. A common mistake in Java is an unbounded queue, which means the pool never grows past its core size, and memory grows without limit under overload."

> **New words**
> - **Core pool size:** threads kept alive even when idle.
> - **Maximum pool size:** the upper bound on threads.
> - **Work queue:** the buffer of tasks waiting.
> - **Cached pool:** one that creates threads on demand and expires idle ones.
> - **Work stealing:** idle workers taking tasks from busy workers' deques.
> - **Thread-local:** data private to a thread.
> - **Rejection policy:** what to do when a task can't be accepted.

### Check yourself

**1. In Java's pool, when are threads beyond the core size created?**
Only when the queue is full; with an unbounded queue they never are.

**2. What should a worker do when a task throws?**
Record the failure for the task and keep running, so the worker survives.

## 3
### Sizing: depends on where time goes

How many workers? The caption: *"Computing: about one per core. Waiting on I/O: many more, limited by the downstream."* The picture adds a `downstream` box reached by `w2>ds`.

### The two kinds of work

A task alternates between **computing** (using the CPU) and **waiting** (for a network reply, a disk read, a lock, a database). Let:

- `C` = CPU time per task
- `W` = waiting time per task

If tasks were entirely computing (`W = 0`), more threads than cores add nothing. If tasks mostly wait, the CPU idles unless other tasks are in flight to use it.

### The formula

For `N` cores, the number of threads to keep every core busy is about:

```
threads ≈ N × (1 + W / C)
```

Brian Goetz's rule (from *Java Concurrency in Practice*), which assumes the CPU is the only thing you want to saturate.

| Workload | W / C | 8 cores → threads |
|---|---|---|
| Pure computing (hashing, image resize) | 0 | **8** |
| Mixed: 5 ms CPU, 20 ms waiting | 4 | 8 × 5 = **40** |
| Mostly waiting: 1 ms CPU, 99 ms waiting (a proxy) | 99 | 8 × 100 = **800** |

That's why a service that mostly waits on databases needs many more threads than cores, and a number-cruncher doesn't.

### The second limit: the downstream

The formula ignores that **waiting is on something**: a database, an API. That resource has its own capacity.

```
Database handles about 50 concurrent queries well.
Your 800 threads would send 800 → the database collapses.
```

So the pool size is the **minimum** of what the CPU and the downstreams allow:

```
threads = min( N × (1 + W/C),  downstream concurrency limit )
```

If you call several downstreams from one pool, a single pool can't respect all limits; use **semaphores per downstream** (previous semaphore lesson), or separate pools (step 7).

### Little's law check

`concurrency = throughput × latency`. To sustain 400 requests/second where each takes 50 ms:

```
400/s × 0.050 s = 20 requests in flight on average → at least 20 workers, say 30 for variance
```

If latency rises to 500 ms (a slow downstream day), the same 400/s needs **200** in flight, and a pool capped at 30 now handles only `30 / 0.5 = 60` requests/second: queues grow, latency grows. That's what a slow dependency does to a service.

### CPU-bound work in Python: processes, not threads

Python's GIL (see the first lesson) means threads cannot run Python code on several cores at once. For CPU-bound work, use a **process pool**:

```python
from concurrent.futures import ProcessPoolExecutor
with ProcessPoolExecutor(max_workers=os.cpu_count()) as pool:
    results = list(pool.map(hash_file, paths))
```

Items are pickled and sent between processes, so pass small inputs and return small results. For I/O-bound work, threads (or `asyncio`) are right.

### How to find the right number: measure

Theory gives a start; **load tests** give the answer:

1. Pick a realistic load generator and workload
2. Run with pool sizes 4, 8, 16, 32, 64, … and record throughput and p99 latency
3. Choose the **knee**: the smallest size at which throughput stops increasing
4. Add some headroom, and **make it configurable**

```
size   throughput   p99
  8     4,100/s     38 ms
 16     7,900/s     41 ms
 32    11,800/s     60 ms     ← knee
 64    12,100/s    210 ms     ← more threads, worse latency
```

Choose 32.

### Practical defaults

| Situation | Starting point |
|---|---|
| CPU-bound, Java/Go/Rust | Number of cores (maybe +1) |
| CPU-bound, Python | A process pool of the cores |
| Blocking I/O to a database | Slightly above the database connection pool size (never more connections than the DB wants) |
| Mixed web server | Hundreds of threads (Tomcat's default is 200), tuned by measurement |
| Calls to a slow third party | Small dedicated pool (5–20) with timeouts |
| Python's `ThreadPoolExecutor` default | `min(32, cpu_count + 4)`: a sensible I/O default |

### Containers and cores

`os.cpu_count()` in a container may report the **host's** cores (64) though the container is limited to 2 (CPU quota). A pool sized from 64 oversubscribes badly. Use `os.sched_getaffinity(0)` or read cgroup limits; Java 10+ and Go 1.25+ are container-aware by default (older Go needs `automaxprocs`).

### Dynamic sizing

Some pools adjust: add threads when the queue grows, remove idle threads after a timeout (cached pool). It helps with variable load, but threads you can't bound are still a risk. Prefer a **fixed maximum** you've tested, plus back-pressure.

### Reading the diagram

The `downstream` box hangs off one worker (`w2>ds`). **However many workers exist, they all end up pushing requests through that one box, so its capacity, not the worker count, is the real limit.** Say what happens to the database if the pool grows from 32 to 800 with the same workload.

### What an interviewer will push on

*"How do you size a thread pool?"* "It depends on where tasks spend their time. CPU-bound: about one per core. If tasks wait on I/O, cores × (1 + wait/compute), capped by what the downstream can handle. Little's law gives a sanity check; then I'd load-test to find the knee where throughput stops growing and p99 latency rises."

*"Why not just use a huge pool for I/O work?"* "Each thread costs memory and switching, and more importantly the downstream, such as a database, collapses beyond its concurrency limit, so a big pool turns a slow dependency into an outage."

> **New words**
> - **CPU-bound:** limited by computation.
> - **I/O-bound:** limited by waiting on external operations.
> - **Knee:** the point where adding more stops helping.
> - **Little's law:** concurrency = throughput × latency.
> - **cgroup / CPU quota:** a container's CPU limit.
> - **Process pool:** workers in separate processes.

### Check yourself

**1. 8 cores, tasks take 5 ms CPU and 45 ms waiting. How many threads?**
`8 × (1 + 45/5) = 80`, subject to downstream limits.

**2. What do you use for CPU-bound Python?**
A process pool, since the GIL prevents threads from running Python code in parallel.

## 4
### Futures: a handle to a later result

When you submit a task, the work happens later and elsewhere. The caption: *"Submit returns at once; reading the future blocks and rethrows any failure."* The callout: *"A future you never read swallows its exception."* The picture adds a `future` box with `c>fut` and `w1>fut:result`.

### The idea: a claim ticket

Think of the token you get at a tailor's shop: you leave the cloth and get a numbered slip. You walk away and do other things; later, you show the slip, and either the stitched shirt is ready or you wait. A **future** (a *promise*, in some languages) is that slip: an object representing a result that doesn't exist yet.

```python
future = pool.submit(fetch_price, "RELIANCE")     # returns immediately
...                                               # do other work meanwhile
price = future.result(timeout=2)                  # block until ready (or raise TimeoutError)
```

States: **pending** → **running** → **done** (with a value) / **failed** (with an exception) / **cancelled**.

### The common operations

| Operation | Python | Java | Meaning |
|---|---|---|---|
| Get the value, waiting | `f.result(timeout)` | `f.get(timeout, unit)` | Blocks; rethrows the task's exception |
| Check | `f.done()` | `f.isDone()` | Non-blocking |
| Cancel | `f.cancel()` | `f.cancel(mayInterrupt)` | Works only if not started (or by interrupt in Java) |
| Exception only | `f.exception()` | n/a | Returns the exception instead of raising it |
| Callback | `f.add_done_callback(fn)` | `thenAccept(...)` (CompletableFuture) | Run `fn` when complete |

### Fan out, then gather

```python
futures = [pool.submit(fetch_price, s) for s in symbols]       # all start in parallel

prices = {}
for s, f in zip(symbols, futures):
    try:
        prices[s] = f.result(timeout=2)
    except Exception as e:
        log.warning("price failed", symbol=s, error=str(e))     # one failure doesn't sink the rest
```

For 20 symbols at 200 ms each, sequential takes 4 s; with 20 workers about 200 ms.

Useful helpers:

```python
from concurrent.futures import as_completed, wait, FIRST_COMPLETED

for f in as_completed(futures):             # handle each result as soon as it's ready
    handle(f.result())

done, pending = wait(futures, timeout=1, return_when=FIRST_COMPLETED)   # the fastest replica wins
```

### The callout: a swallowed exception

```python
pool.submit(risky_job)            # return value ignored
```

If `risky_job` raises, the exception is **stored in the future**. Nothing prints, nothing logs, nothing crashes. The job simply failed, and nobody knows. That's the "future you never read swallows its exception" trap. Ways to avoid:

- **Always read the result** (or `exception()`) for every submitted task, even if only to log
- **Attach a done-callback that logs failures:**

```python
def log_failure(f):
    exc = f.exception()
    if exc:
        log.error("background task failed", exc_info=exc)

pool.submit(risky_job).add_done_callback(log_failure)
```

- Wrap the task body in a `try/except` that logs
- In Go: every goroutine's error must go somewhere (an `errgroup`, a channel); an unrecovered panic in a goroutine crashes the process
- In Java: an `execute(Runnable)` call prints uncaught exceptions to stderr; `submit()` swallows them into the Future (same trap)

### Composing futures

Modern APIs let you chain without blocking:

```java
CompletableFuture<Price> p = CompletableFuture
    .supplyAsync(() -> fetch("RELIANCE"), pool)
    .thenApply(this::convertToRupees)
    .exceptionally(e -> Price.UNKNOWN)
    .orTimeout(2, TimeUnit.SECONDS);
```

```javascript
const [a, b] = await Promise.all([fetchA(), fetchB()]);   // JS / asyncio gather
```

Compose with **all** (wait for all, fail if any fails), **any/race** (first to finish), **allSettled** (collect every outcome, success or failure).

### Blocking on a future inside the same pool: the deadlock

From the deadlock lesson: a task that submits a subtask to the **same bounded pool** and blocks on its future can use up every worker waiting for tasks that have no worker to run on.

```python
pool = ThreadPoolExecutor(2)
def parent():
    return pool.submit(child).result()      # both workers sit in parent(); child can't start
```

Use a separate pool for subtasks, `await` instead of blocking, or restructure (a `ForkJoinPool` handles this by letting waiting workers run other tasks).

### Timeouts: always

`future.result()` with no timeout blocks forever if the task hangs. Give every blocking read a **deadline**:

```python
try:
    value = future.result(timeout=2)
except TimeoutError:
    future.cancel()                  # best effort: only works if not started
    return fallback()                # and the task may still be running! (step 6)
```

A timeout on `result()` stops *you waiting*; it doesn't stop the *task*. Step 6 covers actually stopping it.

### Reading the diagram

A `future` box connects to the submitter (`c>fut`) and to a worker (`w1>fut:result`). **The caller and the worker never meet directly; they meet at the future, which carries the value or the failure across.** Say what travels along the second arrow if the task raised an exception.

### What an interviewer will push on

*"What is a future?"* "A placeholder for a result that will be produced later. Submitting returns it immediately; reading it blocks until the task completes and then returns the value or rethrows the exception. They let me fan out work in parallel and gather results, and compose with callbacks or all/any combinators."

*"What can go wrong with futures?"* "An unread future swallows its exception, so failures vanish silently; I read every result or attach a logging callback. Blocking on a future with no timeout can hang, and blocking on a subtask in the same bounded pool can deadlock."

> **New words**
> - **Future / promise:** a placeholder for an eventual result.
> - **Fan out / gather:** start many tasks, then collect results.
> - **`CompletableFuture`:** Java's composable future.
> - **Callback:** a function run when a future completes.
> - **`as_completed`:** iterate futures as they finish.
> - **Swallowed exception:** an error stored but never observed.

### Check yourself

**1. What happens to an exception in a task whose future you never read?**
It is stored in the future and never surfaces, so the failure is silent.

**2. Does a timeout on `future.result()` stop the task?**
No. It stops you waiting; the task may keep running unless it cooperates with cancellation.

## 5
### Rejection: queue full

What happens when the queue is full and a new task arrives? The caption: *"Run in the caller, reject, or block. Decide before production decides for you."*

### The same three answers, applied to pools

This is back-pressure from the producer–consumer lesson, now with names the executors use.

| Policy | Behaviour | Java name | Effect |
|---|---|---|---|
| **Reject (throw)** | The submit raises an error | `AbortPolicy` (default) | The caller must handle it: return 503, retry later |
| **Caller runs** | The submitting thread runs the task itself | `CallerRunsPolicy` | Self-throttling: the producer is busy running a task, so it submits more slowly |
| **Discard newest** | The new task is silently dropped | `DiscardPolicy` | Data loss: *only with counters, and only for expendable work* |
| **Discard oldest** | The oldest queued task is dropped, new one queued | `DiscardOldestPolicy` | Prefers fresh work |
| **Block** | `submit` waits for space | custom (a bounded queue's `put`) | Natural back-pressure; careful with event loops and request threads |

In Python's `ThreadPoolExecutor` the queue is unbounded, so none of these applies: you add the bound yourself:

```python
class BoundedExecutor:
    def __init__(self, workers, max_queued):
        self._pool = ThreadPoolExecutor(workers)
        self._sem = threading.BoundedSemaphore(workers + max_queued)

    def submit(self, fn, *args, **kw):
        if not self._sem.acquire(blocking=False):           # reject immediately when full
            raise Rejected("pool saturated")
        try:
            fut = self._pool.submit(fn, *args, **kw)
        except BaseException:
            self._sem.release()
            raise
        fut.add_done_callback(lambda _: self._sem.release())
        return fut
```

(The permit is acquired before `try` and released in the callback or on failure: the semaphore leak rule.)

### Caller-runs: elegant throttling

When the queue is full, the **calling** thread does the work itself. Effects:

- The caller is occupied and cannot submit more, so submissions slow naturally
- No task is dropped; no exception is thrown
- But the caller may be a **request thread** that then spends its time on background work (slow responses), or an **event loop** (disaster: it freezes)

Good for internal pipelines; wrong for latency-sensitive callers.

### Deciding by situation

| Caller | Typical choice |
|---|---|
| Web handler | **Reject** quickly (HTTP 503/429 with `Retry-After`) |
| Internal batch producer | **Block** or caller-runs |
| Telemetry, logs | **Drop** with a counter |
| Must-not-lose work | Block upstream, or persist to a durable queue; never silently drop |
| Event loop thread | **Never block, never run in caller**; reject or use an async semaphore |

The caption's instruction, "decide before production decides for you", means: if you don't choose, the default applies. Java's default is to **throw `RejectedExecutionException`**, which in many code bases becomes an unhandled 500 error. Python's default is **no limit** (memory growth). Neither is a considered policy.

### Make rejection observable and recoverable

```python
try:
    fut = executor.submit(handle, req)
except Rejected:
    rejected_total.inc()                                 # metric
    return Response(status=503, headers={"Retry-After": "1"})
```

Alert on rejections. A pool that rejects occasionally is **protecting itself**; one that rejects constantly needs more capacity, a faster downstream, or less load.

### Queue size and the delay budget

From the producer–consumer lesson: `queue length ≈ throughput × acceptable wait`. If the pool completes 800 tasks/s and a task is useless after 2 s, the queue should hold about **1,600** tasks: beyond that, reject. Use **deadlines** to be stricter: stamp each task with a deadline, and let workers **skip** tasks already past it (there's no point processing a request whose client has gone):

```python
def run(task):
    if time.monotonic() > task.deadline:
        expired_total.inc()
        return                                    # skip: nobody is waiting for the answer
    task.run()
```

This prevents the "zombie work" pathology: the queue is full of requests whose clients timed out minutes ago, and the system spends all its effort on answers nobody wants (a metastable failure).

### Priorities and fairness

When some work matters more than other work:

- **Separate pools or queues per class** (interactive vs batch)
- A **priority queue** with aging, so low priority doesn't starve
- Per-tenant limits so one tenant can't fill the queue

### Reading the diagram

The diagram is unchanged: `submit`, `task queue`, three workers, `future`, `downstream`. **The arrow `c>q` is the one that can fail; each policy above is a decision about what that arrow does when the queue box is full.** Say which policy you'd pick for a web request handler, and what the client sees.

### What an interviewer will push on

*"What happens when the pool's queue is full?"* "The rejection policy decides: throw so the caller can return 503, run the task in the caller to self-throttle, block the producer, or drop with a counter. I choose per caller: reject at a user-facing edge, block or caller-runs for internal batch work, drop only for expendable data, and never block an event loop."

*"What's wrong with an unbounded queue plus deadlines ignored?"* "Under overload the queue fills with requests whose clients have already given up, and the pool spends its capacity on useless work. I bound the queue and let workers skip tasks that are past their deadline."

> **New words**
> - **Rejection policy:** what an executor does when it can't accept a task.
> - **Caller-runs:** the submitting thread executes the task.
> - **Deadline:** the time after which a result is worthless.
> - **Zombie work:** processing requests nobody is waiting for.
> - **Metastable failure:** an overload that persists after the trigger is gone.
> - **Retry-After:** header telling clients when to try again.

### Check yourself

**1. Why is caller-runs dangerous on an event-loop thread?**
The loop would spend its time running the task, freezing every other connection.

**2. How do deadlines help a saturated pool?**
Workers can skip tasks whose clients have already given up, saving capacity for live requests.

## 6
### Cancel: cooperate to stop

Starting work is easy; stopping it is not. The caption: *"Signal through a context, an interrupt or a flag that the task checks; give every remote call a deadline."*

### Why cancellation matters

- A user closes the browser: the work is pointless
- A request times out at the gateway: the pool keeps running its task, still holding a connection and CPU
- One of several parallel sub-requests fails: the siblings are now useless
- The service is shutting down: tasks must finish or stop promptly

Without cancellation, abandoned work **accumulates** and resources leak while nobody waits for any result.

### Why you can't just kill a thread

Threads share memory. Killing a thread abruptly (Python has no way; Java's deprecated `Thread.stop()` was removed in recent versions) can leave a **lock held** forever, a **file half-written**, an invariant broken mid-update. So the standard approach everywhere is **cooperative cancellation**: you *ask*; the task *notices* and stops at a safe point.

### The three mechanisms

**1. A flag the task checks**

```python
cancel = threading.Event()

def long_task():
    for chunk in chunks:
        if cancel.is_set():
            cleanup()
            return                          # stop at a safe point between chunks
        process(chunk)

pool.submit(long_task)
...
cancel.set()                                # request cancellation
```

The check must happen **often enough** (per chunk, per loop iteration, before each remote call). A task that loops for 10 minutes without checking can't be stopped.

**2. Interrupts (Java)**

```java
Future<?> f = pool.submit(task);
f.cancel(true);                             // interrupts the worker thread

// inside the task:
while (!Thread.currentThread().isInterrupted()) { ... }
try { Thread.sleep(1000); }
catch (InterruptedException e) {            // blocking calls throw this when interrupted
    cleanup();
    Thread.currentThread().interrupt();     // preserve the flag for callers
    return;
}
```

Never swallow `InterruptedException`: restore the flag or rethrow.

**3. Context propagation (Go and gRPC style)**

```go
ctx, cancel := context.WithTimeout(parent, 2*time.Second)
defer cancel()

req, _ := http.NewRequestWithContext(ctx, "GET", url, nil)   // the HTTP call aborts when ctx ends
select {
case res := <-work(ctx):
    use(res)
case <-ctx.Done():
    return ctx.Err()                          // deadline exceeded or cancelled
}
```

A `context` carries a **deadline** and a **cancel signal** down the call tree: cancelling the parent cancels all children. gRPC propagates deadlines across services automatically. Python's `asyncio` offers `task.cancel()` (raises `CancelledError` at the next `await`), `asyncio.timeout()`.

### Deadlines on every remote call

The callout in the caption: *"give every remote call a deadline."* A call without a timeout can block forever, holding a worker, and a pool full of workers stuck on hung calls is a dead service.

```python
requests.get(url, timeout=(1, 3))           # (connect timeout, read timeout) seconds
```

Many libraries default to **no timeout** (Python `requests`, for example). Rule: **every network call, lock acquisition and queue wait has a timeout.**

**Deadline propagation:** if a request has 2 s in total and spent 0.5 s already, the next call should get at most 1.5 s, not a fresh 2 s. Pass a *deadline* (absolute time), not just a duration, down the chain.

### What cancellation can't do

- **Interrupt CPU-bound code** that never checks the flag
- **Undo side effects** already done (a payment sent, a row inserted): design operations to be **idempotent**, or compensate
- **Guarantee that the task stopped**: `future.cancel()` in Python returns `False` if the task is already running; cancelling is a *request*
- **Stop a blocking system call** in Python threads (a thread stuck in `socket.recv` without a timeout), so use timeouts

### Cleaning up on cancellation

```python
def task(cancel):
    conn = pool.acquire()
    try:
        for row in rows:
            if cancel.is_set():
                conn.rollback()
                return
            conn.insert(row)
        conn.commit()
    finally:
        pool.release(conn)                  # resources always returned
```

`finally`/`defer`/context managers ensure that permits, connections and locks aren't leaked by an early exit. Cancellation is just another exception path.

### Structured cancellation of groups

When sub-tasks belong together, cancel them together:

- If one fails, cancel the rest (fail fast)
- If the parent is cancelled, cancel all children
- Wait for all children to *actually stop* before returning, so none outlive their parent

Python `asyncio.TaskGroup`, Go `errgroup.WithContext`, Java `StructuredTaskScope` (the structure from the async lesson).

### Shutdown is cancellation of everything

On `SIGTERM`: stop accepting, set the global cancel signal (or let tasks drain), wait up to the grace period, then force-stop (abandon, log what was lost). The same mechanism.

### Reading the diagram

The picture shows `submit`, `task queue`, workers, `future` and `downstream`. **A cancel signal travels the opposite way to a request: from the future back to the worker, and from the worker to the `downstream` call it is making.** Say which of those two hops is missing if a task keeps hammering the downstream after its caller gave up.

### What an interviewer will push on

*"How do you cancel a running task in a thread pool?"* "Cooperatively. Threads can't be safely killed, so I signal through an event or interrupt or a context, and the task checks it between units of work and at blocking calls, cleans up in a finally block and exits. Every remote call also has a timeout or deadline so nothing hangs a worker."

*"What does a timeout on `future.result()` do?"* "It only stops the caller waiting. The task keeps running unless I also cancel it, so I'd cancel the future and signal the task, and make sure its own downstream calls have deadlines."

> **New words**
> - **Cooperative cancellation:** the task checks a signal and stops itself.
> - **Interrupt:** Java's mechanism to wake and signal a blocked thread.
> - **Context:** an object carrying a deadline and cancel signal (Go).
> - **Deadline propagation:** passing remaining time down a call chain.
> - **Idempotent:** safe to repeat; the same effect as once.
> - **Fail fast:** stop everything on the first failure.

### Check yourself

**1. Why not just kill a worker thread?**
It may hold locks or leave shared data half-updated, so the rest of the program could deadlock or see corrupt state.

**2. Why propagate a deadline rather than a fresh timeout at each hop?**
Otherwise the chain's total time can exceed what the original caller allowed, wasting work after the caller has given up.

## 7
### Isolation: one pool per dependency

Last, the failure that pools make *worse* if used carelessly. The caption: *"A slow dependency then exhausts only its own workers, not the whole service."* The callout: *"This is the bulkhead pattern; pair it with a circuit breaker."*

### The shared-pool failure

One pool of 50 workers serves all requests. Most requests call the product database (fast). Some call a recommendations service.

```
Normal day:  recommendations answers in 50 ms.
Bad day:     recommendations hangs (30 s timeouts).
```

Every request that calls it ties up a worker for 30 s. At 20 such requests per second, the arithmetic is:

```
20/s × 30 s = 600 workers needed; the pool has 50
→ within about 3 seconds all 50 workers are stuck waiting on recommendations
→ requests that never touch recommendations (home page, checkout) queue behind them
→ the whole site is down because ONE optional dependency is slow.
```

A slow dependency becomes a **total outage** because they share one resource. This is how many real incidents unfold.

### The bulkhead

Ships are divided into watertight compartments (**bulkheads**) so a hull breach floods one compartment, not the whole vessel. Apply the same: **separate pools for separate dependencies**.

```python
db_pool    = ThreadPoolExecutor(max_workers=30, thread_name_prefix="db")
recs_pool  = ThreadPoolExecutor(max_workers=5,  thread_name_prefix="recs")      # small, isolated
pay_pool   = ThreadPoolExecutor(max_workers=10, thread_name_prefix="payments")

def product_page(pid):
    product = db_pool.submit(load_product, pid).result(timeout=1)
    try:
        recs = recs_pool.submit(load_recs, pid).result(timeout=0.2)
    except Exception:
        recs = []                                  # degrade gracefully: page without recommendations
    return render(product, recs)
```

Now when `recs_pool`'s 5 workers are all stuck, further recommendation calls **fail fast** (rejected or timing out in 0.2 s) and the page renders without recommendations. The 30 database workers and 10 payment workers are untouched. The damage is limited to one feature.

### Variants of a bulkhead

| Variant | How | When |
|---|---|---|
| **Separate thread pools** | As above | Blocking calls |
| **Semaphore bulkhead** | A semaphore limits concurrent calls to a dependency; the call runs in the caller's thread | Cheaper (no extra threads); async code |
| **Separate processes / instances** | Distinct deployments for risky features | Strong isolation, e.g. separate payment service |
| **Per-tenant limits** | Each customer gets a share | Multi-tenant fairness |
| **Connection pools per dependency** | Each downstream has its own pool | Standard |

```python
recs_slots = asyncio.Semaphore(5)

async def load_recs(pid):
    if recs_slots.locked():
        raise Rejected()                           # all 5 busy: shed immediately
    async with recs_slots:
        return await asyncio.wait_for(client.get_recs(pid), timeout=0.2)
```

### Pair it with a circuit breaker

A bulkhead limits **how many** calls are stuck. A **circuit breaker** stops making the calls at all while the dependency is known to be failing:

```
CLOSED ──(failure rate > threshold)──▶ OPEN ──(after cool-down)──▶ HALF-OPEN
  ▲                                      │ calls fail instantly          │ a few trial calls
  └──────────(trial calls succeed)───────┴───────────(trial fails)───────┘
```

- **Closed:** calls go through; failures are counted
- **Open:** calls fail immediately (no waiting, no load on the struggling service) for a cool-down period
- **Half-open:** a few probe calls; success closes the circuit, failure reopens it

Libraries: Resilience4j (Java), Polly (.NET), `pybreaker` (Python), Hystrix (retired but the origin of the vocabulary), service meshes such as Envoy and Istio.

Together: **timeouts** limit how long a call can hang; the **bulkhead** limits how many can hang; the **breaker** stops calling at all; a **fallback** gives the user something useful (cached recommendations, an empty list).

```python
@breaker                                           # open → raises CircuitOpen at once
def load_recs(pid): ...

try:
    recs = load_recs(pid)
except (CircuitOpen, Rejected, TimeoutError):
    recs = cached_popular_items()                  # degrade
```

### Other resilience companions

| Tool | Purpose |
|---|---|
| **Timeouts / deadlines** | Don't wait forever |
| **Retries with back-off and jitter** (with a **retry budget**) | Ride out blips without amplifying overload |
| **Fallbacks / graceful degradation** | Something useful when a part fails |
| **Load shedding** | Reject early under overload |
| **Rate limiting** | Protect a dependency from you |
| **Hedged requests** | Send a second request after a delay to cut tail latency (only for idempotent calls) |

### Sizing the isolated pools

Use the rule from the sizing step per dependency: the pool should be about `throughput × latency` for that dependency at its **normal** latency, plus headroom, and **no larger than the dependency can handle**. A tiny pool for a non-critical feature is a *feature*: it limits its blast radius.

```
Recommendations: 100 req/s × 0.05 s = 5 workers in flight → pool of 8 (headroom), queue of 0–10
```

### Verifying isolation

Don't assume: **test it**. In staging, make a dependency slow (inject 30 s latency with a proxy, a fault-injection tool, or Chaos Engineering experiments) and check that the other features still work and the failing feature degrades gracefully. Look at pool metrics per dependency: active workers, queue length, rejections, breaker state.

### The whole answer, in one minute

> "A thread pool reuses a fixed set of workers fed by a queue, because a thread per request costs creation time and memory, wastes time switching, and has no ceiling, so a spike or a slow dependency can exhaust the process. I size it by where time goes: about one thread per core for CPU work, and cores × (1 + wait/compute) for I/O, capped by what the downstream handles, then load-test for the knee. Submit returns a future; I read every result with a timeout, because an unread future swallows its exception. The queue must be bounded and I choose the rejection policy deliberately, rejecting at a user-facing edge, blocking or caller-runs for internal batches, and skipping tasks past their deadline. Cancellation is cooperative through a flag, interrupt or context, with a deadline on every remote call. Finally I isolate dependencies with a pool or semaphore per dependency, the bulkhead pattern, plus a circuit breaker and a fallback, so one slow service exhausts only its own workers."

### Reading the diagram

The final diagram has the queue, the workers, the future and the downstream. **A bulkhead would split the worker group into several smaller groups, each with its own downstream arrow, so a hang on one arrow can't reach the others.** Say which dependency in your own service most deserves a small private pool.

### What an interviewer will push on

*"A downstream service becomes slow and your whole service goes down. Why, and how do you prevent it?"* "Requests calling it hold workers for the full timeout, so with a shared pool all workers get stuck and unrelated requests queue behind them. I prevent it with timeouts, a separate bounded pool or semaphore per dependency, a circuit breaker so we stop calling a failing service, and a fallback so the feature degrades instead of failing the whole page."

*"Explain a circuit breaker."* "It counts failures to a dependency. When the failure rate crosses a threshold it opens, so calls fail immediately without waiting or adding load. After a cool-down it goes half-open and lets a few trial calls through; if they succeed it closes, otherwise it reopens."

> **New words**
> - **Bulkhead:** isolating resources so a failure stays contained.
> - **Circuit breaker:** stops calls to a failing dependency, then probes for recovery.
> - **Graceful degradation:** serving a reduced result instead of failing.
> - **Fallback:** an alternative result when a call fails.
> - **Blast radius:** how much a failure affects.
> - **Hedged request:** a duplicate sent after a delay to reduce tail latency.
> - **Fault injection / chaos engineering:** deliberately causing failures to test resilience.

### Check yourself

**1. Why does one shared pool turn a slow optional dependency into a full outage?**
Calls to it hold workers for the whole timeout until none remain for other requests.

**2. What does a circuit breaker add to a bulkhead?**
It stops sending calls to a dependency known to be failing, so no workers are tied up at all, and it probes for recovery.

**3. Why give a non-critical feature a small pool?**
It limits how many workers it can ever consume, and so its blast radius.
