## 1
### Limit: too many at once

Picture the single-lane road to a hill temple near Madurai on a festival morning. The road can comfortably carry a handful of vehicles at a time. If two thousand arrive together, nobody moves: everyone is stuck in everyone else's way, and the whole queue takes *longer* than if a traffic constable had let them up in groups of twenty.

Software has the same shape. The caption: *"A hundred threads hitting a database that serves three connections well makes everything slow."* The picture shows `worker 1`, `worker 2`, `worker 3` and a `database`, with nothing between them yet.

### Why "more at once" can be slower

A database (or an API, a disk, a GPU) has a **sweet spot** of concurrency:

```
Concurrent requests →     1      3      10     50     200
Throughput (req/s)    →  120    330    340    280     90      ← it rises, flattens, then falls
Latency (ms)          →    8      9     29    180    2,200
```

At 3 requests it's busy and efficient. Past that, requests queue inside the database, memory for each connection piles up, the cache is thrashed, timeouts begin, and retries add **more** load. The system can enter a **collapse**: lots of busy work, little useful output.

The same happens with:

- **Database connections** (each takes memory; PostgreSQL commonly handles a few hundred well, not thousands)
- **Outbound HTTP calls** to a partner that rate-limits you
- **File descriptors** (a process has a limit, often 1,024 by default)
- **CPU-heavy jobs** (more threads than cores only add switching)
- **Memory-heavy tasks** (ten image conversions at 500 MB each exhaust 8 GB)
- **Expensive licences or devices** (three GPUs, five seats on a software licence)

### What we need

A way to say: *"at most N of you may be inside this part at the same moment; the rest wait their turn."* A **mutex** is the special case N = 1. We want N = 3, or 10, or 50.

### Not the same as a thread pool

A **thread pool** limits how many threads *exist*. But often you have *many* threads (or async tasks) and want to limit how many may do **one specific expensive thing** at once. The 100 workers might be fine for CPU work, while only 3 should touch the database simultaneously. A pool limits workers overall; a **semaphore** limits entry to a particular section.

```
100 request-handling threads
        │   most of the time: parsing, computing, formatting (fully parallel)
        ▼
   [ semaphore: 3 permits ]  ← only here do we limit
        │
     database
```

### A first sketch (the idea)

```python
db_slots = threading.Semaphore(3)         # 3 permits

def handle(request):
    parse(request)                        # unlimited concurrency
    with db_slots:                        # take a permit; wait if none are free
        result = query_database(request)  # at most 3 threads here at a time
    return format(result)                 # unlimited again
```

That `with db_slots:` is the entire idea; the next steps explain how it works and how it goes wrong.

### Back-pressure and the alternative of failing fast

When all permits are taken, a thread has three options:

| Option | Behaviour | When |
|---|---|---|
| **Wait** (block) | Queue until a permit is free | Internal work where waiting is acceptable |
| **Wait with timeout** | Give up after, say, 2 s and return an error | User-facing paths: better to say "busy" than to hang |
| **Reject immediately** (try-acquire) | Fail at once if no permit | Load shedding: protect the service |

Unlimited queues of waiting threads hide overload until memory runs out. A bounded wait is a **back-pressure** signal to callers.

### Reading the diagram

Four boxes: `worker 1`, `worker 2`, `worker 3` and `database`, with no arrows yet. **Imagine each worker pointing straight at the database; with a hundred workers that is the problem, and the next step puts a gate between them.** Say what would happen to latency in the table above if 200 workers arrived at once.

### What an interviewer will push on

*"Why limit concurrency at all? More parallelism should be faster."* "Resources have a sweet spot. Past it, requests queue inside the resource, memory and switching costs rise, timeouts trigger retries, and throughput can collapse. Capping concurrency at about what the resource handles well keeps latency predictable."

*"How is that different from a thread pool?"* "A pool bounds how many workers exist. A semaphore bounds how many may be inside one particular section, such as database calls, while the rest of the work stays fully parallel."

> **New words**
> - **Concurrency limit:** the maximum number of simultaneous users of a resource.
> - **Sweet spot:** the concurrency level that gives the best throughput.
> - **Collapse (congestion collapse):** throughput falling as load rises.
> - **Back-pressure:** pushing slowness back to the callers.
> - **Load shedding:** rejecting work to protect the system.

### Check yourself

**1. What happens to throughput if you keep adding concurrent requests past the sweet spot?**
It flattens and then falls as queuing, memory use and timeouts increase.

**2. How does a semaphore differ from a thread pool?**
A pool limits how many workers exist; a semaphore limits how many may enter one specific section at once.

## 2
### Permits: acquire, use, release

The tool is the **semaphore**, invented by Edsger Dijkstra in 1965. The caption: *"The semaphore counts free slots. A thread waits when there are none."* The `changes` line reads `+ bounded concurrency`, and the picture now shows `semaphore(3 permits)` between the workers and the database.

### How it works

A semaphore is a **counter** with two operations (Dijkstra called them P and V, in Dutch; modern names are below):

| Operation | Also called | What it does |
|---|---|---|
| **acquire** | `P`, `wait`, `down`, `acquire` | If the count is above zero, subtract one and continue; if it's zero, **wait** until another thread releases |
| **release** | `V`, `signal`, `up`, `release` | Add one to the count and wake a waiter |

```
Semaphore(3): count = 3
T1 acquire → 2     T2 acquire → 1     T3 acquire → 0
T4 acquire → count is 0, T4 waits
T1 release → count 1 → T4 is woken, takes it → 0
```

At any moment, `3 − count` threads are inside the guarded section.

### The code

```python
import threading

class ConnectionGate:
    def __init__(self, limit):
        self._sem = threading.Semaphore(limit)

    def run(self, work):
        with self._sem:                 # acquire; release on leaving, even on error
            return work()

gate = ConnectionGate(3)
results = [gate.run(lambda: query(i)) for i in range(100)]   # imagine these on 100 threads
```

In Java: `Semaphore s = new Semaphore(3); s.acquire(); try { ... } finally { s.release(); }`. In Go a **buffered channel** is the idiom:

```go
sem := make(chan struct{}, 3)       // capacity 3 = 3 permits
sem <- struct{}{}                   // acquire (blocks when full)
defer func() { <-sem }()            // release
```

### A trace with timing

Three permits, five tasks A–E, each taking 100 ms inside the section, all arriving at t = 0:

```
t=0      A, B, C acquire (count 0). D, E wait.
t=100    A, B, C finish and release → D, E acquire (count 1).
t=200    D, E finish.
Total: 200 ms for five tasks, not 500 ms (one at a time) and no overload.
```

With a mutex (1 permit) it would be 500 ms; with unlimited concurrency it might be 100 ms in theory, but the database melts under 100 simultaneous calls in practice. The semaphore gives the controlled middle.

### A mutex is a semaphore with one permit, almost

`Semaphore(1)` (a **binary semaphore**) behaves like a mutex, with one important difference: a semaphore has **no owner**. Any thread may release it, even one that never acquired it. That's sometimes useful (one thread signals another, step 4) and sometimes dangerous (a stray extra `release` raises the count above the limit, silently allowing more concurrency than intended). A mutex is owned: only the holder may unlock it. Prefer a mutex for mutual exclusion; use a semaphore for counting and signalling.

### Fairness and waking order

Waiters are typically woken in arrival order (FIFO) in most implementations, but not guaranteed. Java's `new Semaphore(3, true)` requests fairness explicitly.

### Variants

- **`try_acquire` / `acquire(blocking=False)`:** return immediately with success or failure (load shedding)
- **`acquire(timeout=...)`:** wait up to a limit
- **`acquire(n)` / `release(n)`** (Java): take several permits at once, e.g. for a "weighted" resource where a big job needs 3 permits and a small one needs 1
- **`BoundedSemaphore`** (Python): raises an error if you release more than you acquired, catching the "extra release" bug

```python
slots = threading.BoundedSemaphore(3)       # releasing a 4th time raises ValueError
```

Use `BoundedSemaphore` by default, since it turns a silent over-release into a loud error.

### Where semaphores show up in the wild

| Use | Permits represent |
|---|---|
| Database connection limiting | Free connections |
| Rate limiting outbound calls | Calls allowed in flight |
| Bounded buffer (classic textbook) | `empty_slots` and `full_slots` counters |
| Download manager | Concurrent downloads |
| Parking lot gate | Free spots |
| GPU job scheduler | Free GPU units |
| `asyncio.Semaphore` | Concurrent tasks inside a coroutine section |

```python
import asyncio
sem = asyncio.Semaphore(10)
async def fetch(url):
    async with sem:                         # at most 10 requests in flight, across thousands of tasks
        return await http.get(url)
```

This `asyncio` use is among the most common today: thousands of cheap tasks, a few permits.

### A limit is a design choice, not a magic number

How to pick N:

- Start from the resource's documented or measured **sweet spot** (the database's connection pool size, the partner's allowed concurrency)
- Use **Little's law:** concurrency = throughput × latency. To sustain 300 requests/second at 10 ms each, you need only about `300 × 0.010 = 3` in flight
- **Measure** throughput and p99 latency at different limits and choose the knee
- Make it **configurable**, as the right value changes with hardware

### Reading the diagram

A `semaphore(3 permits)` box appears between the three workers and the database: `w1>sem`, `w2>sem`, `w3>sem` and `sem>db`. **All workers go through the semaphore; only up to three get past it at once.** Say what happens to a fourth worker that arrives while all three permits are in use.

### What an interviewer will push on

*"What is a semaphore?"* "A counter of permits with acquire and release. Acquire takes a permit, waiting if none are free; release returns one and wakes a waiter. Initialised to N, it lets at most N threads into a section, so it limits concurrency, and with one permit it behaves like a mutex without an owner."

*"How do you choose the number of permits?"* "From the resource's measured sweet spot, using Little's law as a sanity check, and I'd make it configurable. Then I'd watch latency and throughput and adjust."

> **New words**
> - **Semaphore:** a counter of permits controlling access.
> - **Permit:** one unit of allowed concurrency.
> - **P / V:** Dijkstra's original names for acquire and release.
> - **Binary semaphore:** a semaphore with one permit.
> - **`BoundedSemaphore`:** a semaphore that forbids releasing more than acquired.
> - **Little's law:** average concurrency = throughput × latency.

### Check yourself

**1. With `Semaphore(3)` and five 100 ms tasks arriving together, how long until all finish?**
About 200 ms: three run first, then the other two.

**2. What is the main difference between a mutex and a binary semaphore?**
A semaphore has no owner, so any thread may release it, whereas a mutex must be released by its holder.

## 3
### Leaks: the forgotten release

Semaphores have a failure mode that mutexes make loud and semaphores make quiet. The caption: *"An error path that skips release shrinks the pool a little each time until nothing runs."* And the callout: *"acquire just before the try, release in finally."*

### How a leak happens

```python
def handle(req):
    sem.acquire()                    # take a permit
    result = query(req)              # raises an exception on a bad request
    sem.release()                    # never reached on the error path!
    return result
```

Every time `query` raises, one permit is **lost forever**. With 3 permits, after three failed requests the count is **zero** and every later request waits, including healthy ones. The service appears to freeze: no crash, no error message, threads just parked on `acquire`. This is a **permit leak**.

```
Start:       permits = 3
Request 1 fails: permits = 2  (leaked)
Request 2 fails: permits = 1
Request 3 fails: permits = 0
Request 4 (perfectly fine): waits... forever.
```

It's insidious because the failure and the symptom are far apart: errors happen on Monday, the hang appears on Tuesday, with a stack dump showing everyone waiting in `acquire`, and nothing that looks wrong in those threads.

### The fix: release in a finally

```python
sem.acquire()
try:
    result = query(req)
finally:
    sem.release()                    # runs on success AND on any exception
return result
```

Even simpler and harder to forget, use the context manager:

```python
with sem:
    result = query(req)
```

**The precise placement** matters, per the callout: *acquire just before the `try`*, **not inside it**:

```python
# WRONG
try:
    sem.acquire()                    # if acquire itself fails (timeout, interrupt)...
    work()
finally:
    sem.release()                    # ...we'd release a permit we never took → count too high!
```

If `acquire` raises (a timeout or an interrupt), the `finally` would still release, **over-releasing** and letting more than N threads in later. So the correct shape is: acquire (outside), then `try`, then `finally: release`.

```python
if not sem.acquire(timeout=2):
    raise Busy()                     # we did NOT get a permit; nothing to release
try:
    work()
finally:
    sem.release()
```

### Other ways to leak

| Cause | Example |
|---|---|
| **Early return** | A `return` between acquire and release |
| **Exception** | Unhandled error in the section |
| **Thread killed or cancelled** | A worker is cancelled mid-section without cleanup |
| **Release in a different branch** | Only the success branch releases |
| **Async cancellation** | An `asyncio` task cancelled while holding a permit (use `async with`) |
| **Permit passed to another thread that never releases** | Ownership-less semaphores make this easy |
| **A crash of a whole process** (for cross-process semaphores) | Permits held by a dead process stay held |

### The opposite bug: over-release

An extra `release` makes the count too high, quietly allowing 4 concurrent threads where you meant 3. The limit is eroded and the database melts under load that "should" have been capped. `BoundedSemaphore` raises on this, which is why to prefer it.

### Detecting leaks

Because the symptoms are quiet, add visibility:

```python
class MeteredSemaphore:
    def __init__(self, n, name):
        self._sem = threading.BoundedSemaphore(n)
        self._n, self._name = n, name
        self._in_use = 0
        self._lock = threading.Lock()

    def __enter__(self):
        self._sem.acquire()
        with self._lock:
            self._in_use += 1
            gauge(self._name + ".in_use", self._in_use)       # export as a metric
    def __exit__(self, *exc):
        with self._lock:
            self._in_use -= 1
            gauge(self._name + ".in_use", self._in_use)
        self._sem.release()
```

A metric of **permits in use** climbing steadily and never returning to zero when traffic stops is the signature of a leak. Also alert when **wait time** to acquire grows, or when `in_use == limit` for a long time.

Use **timeouts** on acquire, as they turn a silent freeze into a visible error:

```python
if not sem.acquire(timeout=5):
    log.error("semaphore wait timed out", sem=name, in_use=limit)
    raise TooBusy()
```

### Design to make leaks impossible

- **Always use `with`/`async with`**, never raw acquire and release pairs in application code
- **Wrap the semaphore in a helper** that only exposes a context manager or a `run(fn)` method, so callers can't forget
- **Don't pass permits between threads.** Acquire and release in the same function
- **Tie permits to scope:** Go's `defer`, Java's `try-with-resources` (with a small `AutoCloseable` wrapper), C++ RAII guards

```go
func (g *Gate) Do(fn func()) {
    g.sem <- struct{}{}
    defer func() { <-g.sem }()      // defer: runs even on panic
    fn()
}
```

### A practical anecdote

A reporting service limited concurrent exports to 4 with a semaphore. A bad CSV made one code path raise inside the section; the `release` sat after it. Each bad upload leaked a permit. After four bad uploads over a week, exports silently stopped; users reported "the export button just spins". The fix was one line (`with sem:`), plus a metric that would have shown permits in use climbing days earlier.

### Reading the diagram

The picture is the same as step 2: three workers, the `semaphore(3 permits)` and the `database`. **A leak removes one of the three "slots" in the semaphore box permanently, though the picture looks unchanged.** Say which line in the "WRONG" snippet fails to run when `query` raises.

### What an interviewer will push on

*"What can go wrong with semaphores?"* "Leaks: if an error path skips the release, the available permits shrink until everything blocks. And over-release, which lets more threads in than intended. I always acquire just before a try and release in finally, or use a context manager, prefer a bounded semaphore, and add a metric of permits in use plus timeouts on acquire."

*"Why acquire outside the try?"* "If acquire fails or times out, the finally would release a permit that was never taken, raising the count above the limit."

> **New words**
> - **Permit leak:** permits lost because a release never ran.
> - **Over-release:** releasing more than was acquired.
> - **`finally`:** code that runs whether or not an exception occurred.
> - **RAII:** tying a resource's release to a scope (C++).
> - **Gauge:** a metric whose value goes up and down.

### Check yourself

**1. Why does a leak make the service hang rather than crash?**
The permits run out, and every later thread waits forever in `acquire`, with no error raised.

**2. Where should `acquire` sit relative to `try/finally`?**
Immediately before the `try`, outside it, so a failed acquire doesn't trigger a release.

## 4
### Signalling: order with zero permits

A semaphore doesn't have to start full. The caption: *"Start at zero: the waiter blocks until another thread releases. This expresses 'B runs after A'."* This shows the second use of the tool: not **limiting** but **signalling**.

### Starting at zero

```python
done = threading.Semaphore(0)       # zero permits to begin with

def worker_a():
    prepare_data()                  # step A
    done.release()                  # "A is finished": adds a permit

def worker_b():
    done.acquire()                  # blocks until A releases
    use_data()                      # step B: guaranteed to happen after A's prepare_data
```

If B runs first, `acquire` finds zero permits and sleeps. When A calls `release`, the count becomes 1 and B wakes, taking it back to 0. If A finishes before B starts, the permit is **already there**, and B's `acquire` returns immediately. Either way, **B's work happens after A's**. The picture shows two workers and `semaphore(3 permits)`, whose arrows `w1>sem` and `w2>sem` hint at one thread signalling and another waiting.

### Memory: the difference from a condition variable

Remember that condition variables are **memoryless**: a `notify` with no waiter is lost. A semaphore **remembers**: a `release` with no waiter simply raises the count, so a *later* acquire succeeds. This makes semaphores convenient for one-off "event happened" signals, with no need for a predicate and loop:

| | Condition variable | Semaphore |
|---|---|---|
| Remembers a signal when nobody waits | **No** (the predicate is the truth) | **Yes** (the count) |
| Needs a lock and a predicate | Yes | No |
| Typical use | "wait until this state holds" | "wait for N occurrences of an event" |

### Counting events

Each `release` is one event; each `acquire` consumes one. So `Semaphore(0)` is a **counter of pending events**:

```python
jobs_ready = threading.Semaphore(0)
queue = collections.deque()
qlock = threading.Lock()

def producer(job):
    with qlock:
        queue.append(job)
    jobs_ready.release()            # one more job available

def consumer():
    jobs_ready.acquire()            # wait for a job to exist
    with qlock:
        job = queue.popleft()       # guaranteed non-empty: we consumed a permit that was released after the append
    handle(job)
```

Three jobs produced before any consumer starts: count = 3; three consumers pass without waiting. This is the classic **producer-consumer with semaphores**, covered next lesson (with a second semaphore for "free space").

### Enforcing an order among several threads

Print "A", "B", "C" in order from three threads:

```python
s_a, s_b, s_c = threading.Semaphore(1), threading.Semaphore(0), threading.Semaphore(0)

def run_a():
    for _ in range(3):
        s_a.acquire(); print("A"); s_b.release()
def run_b():
    for _ in range(3):
        s_b.acquire(); print("B"); s_c.release()
def run_c():
    for _ in range(3):
        s_c.acquire(); print("C"); s_a.release()
```

Output: `A B C A B C A B C`. Each thread waits on *its* semaphore, does its step, and releases the *next* one. It's a favourite interview puzzle (print in order, alternating threads, "FooBar" from LeetCode), and always solved by chaining semaphores that start at 1 for the first and 0 for the others.

### Rendezvous: two threads meet

```python
a_arrived, b_arrived = threading.Semaphore(0), threading.Semaphore(0)

def thread_a():
    stage1_a()
    a_arrived.release(); b_arrived.acquire()    # signal I'm here, wait for B
    stage2_a()

def thread_b():
    stage1_b()
    b_arrived.release(); a_arrived.acquire()
    stage2_b()
```

Neither starts stage 2 until both finish stage 1. (Do the `release` **before** the `acquire`, or both wait and neither releases: a deadlock. This is the classic order-matters detail.) A reusable version for N threads is a barrier (step 6).

### Semaphore versus Event versus Future

| Tool | Best for |
|---|---|
| **`Semaphore(0)`** | Counting several events; one release per consumer |
| **`Event`** | A one-shot "it's ready" flag that **all** waiters see (`set()` wakes everyone; stays set) |
| **`Future` / `Promise`** | One value produced once, awaited by someone, with an exception path |
| **Condition variable** | Waiting on a state predicate with a lock |
| **Queue** | Passing the *data* along with the signal |

If the signal carries data ("here is the job"), a **queue** is usually simpler than a semaphore plus a list plus a lock. Use `Semaphore(0)` mostly when only the *count of events* matters.

### The semantics of "wait for N things"

Starting at zero and releasing N times from N threads lets one coordinator wait for all:

```python
finished = threading.Semaphore(0)
for task in tasks:
    pool.submit(lambda t=task: (run(t), finished.release()))
for _ in tasks:
    finished.acquire()              # N acquires: returns after N completions
```

This works, but there's a more direct tool (the **latch**, next step) that expresses "wait for N" in one line.

### Mistakes with signalling

- **Over-releasing:** two releases for one event lets two waiters through
- **Releasing before the data is ready:** put `release` strictly **after** the state change it announces
- **Waiting without a timeout** on a signal that may never come (the other thread died): use `acquire(timeout=...)` for robustness
- **Reusing a one-shot semaphore** for repeated rounds without resetting

### Reading the diagram

Only `worker 1`, `worker 2` and the `semaphore(3 permits)` are shown, with arrows `w1>sem` and `w2>sem`. **Read the semaphore here as a mailbox of zero permits: worker 1 puts one in, worker 2 takes it out.** Say what happens if worker 2 reaches `acquire` before worker 1 reaches `release`.

### What an interviewer will push on

*"How do you make thread B run after thread A with a semaphore?"* "Create a semaphore with zero permits. A releases it when it finishes; B acquires it before starting. If B arrives first it sleeps, and if A finished first the permit is already waiting, so B proceeds. Unlike a condition variable, the semaphore remembers the signal."

*"Print A, B, C alternately with three threads."* "Three semaphores: the first starts at one and the others at zero. Each thread acquires its own, prints, and releases the next one's, in a cycle."

> **New words**
> - **Signalling:** using a semaphore to tell another thread that something happened.
> - **Rendezvous:** two threads wait for each other at a point.
> - **One-shot:** used once, then spent.
> - **Event:** a flag that, once set, releases all waiters.
> - **Future / promise:** a placeholder for a result produced later.

### Check yourself

**1. What does a semaphore remember that a condition variable doesn't?**
Signals sent when nobody was waiting: the count stays raised for a later acquire.

**2. In a rendezvous, why release before acquire?**
If both threads acquire first, each waits for the other's release and neither proceeds (deadlock).

## 5
### Latch: wait for N events

A specific pattern comes up constantly: **start several workers and wait until they have all finished.** The caption: *"The main thread blocks until every worker has reported once. It never resets."* This is a **latch**. The picture's `barrier` box is joined by `w1>gate`, `w2>gate`, `w3>gate` and `gate>next`: three workers feed the gate, which opens onto the `next phase`.

### The idea

A **countdown latch** starts with a count N. Each worker calls `count_down()` when done (reducing the count). Anyone who calls `wait()` blocks until the count reaches zero, then **everyone waiting is released, and the latch stays open forever.** It cannot be reset, hence "never resets".

```
Latch(3):   count 3
worker 1 done → 2        worker 2 done → 1        worker 3 done → 0 → gate opens: main continues
```

Java ships it as `CountDownLatch`; Go as `sync.WaitGroup` (with `Add`, `Done`, `Wait`); Python has no direct class (use `Thread.join`, `concurrent.futures.wait`, or build it), though `queue.Queue.join()` is similar.

### Java

```java
CountDownLatch done = new CountDownLatch(3);
for (int i = 0; i < 3; i++) {
    executor.submit(() -> {
        try { doWork(); }
        finally { done.countDown(); }       // in finally: even a failure counts as "finished"
    });
}
done.await();                               // main waits for all three
```

### Go

```go
var wg sync.WaitGroup
for i := 0; i < 3; i++ {
    wg.Add(1)
    go func() {
        defer wg.Done()
        doWork()
    }()
}
wg.Wait()
```

(`wg.Add(1)` is called *before* starting the goroutine, in the parent. Calling `Add` inside the goroutine would race with `Wait`.)

### Python, built from a condition

```python
class Latch:
    def __init__(self, count):
        self._count = count
        self._cond = threading.Condition()

    def count_down(self):
        with self._cond:
            self._count -= 1
            if self._count == 0:
                self._cond.notify_all()          # open the gate for every waiter

    def wait(self, timeout=None):
        with self._cond:
            return self._cond.wait_for(lambda: self._count == 0, timeout)
```

Using the guarded-wait pattern from the condition-variable lesson, as it should be: `wait_for` loops on the predicate.

In day-to-day Python, a `ThreadPoolExecutor` does this for you:

```python
from concurrent.futures import ThreadPoolExecutor, wait
with ThreadPoolExecutor(3) as ex:
    futures = [ex.submit(work, i) for i in range(3)]
    wait(futures)                                 # block until all are done
```

### Two kinds of latch use

**1. "Wait for all workers" (join-like):** the main thread waits for N workers to finish, as above.

**2. "Starting gun":** workers wait for the main thread to say *go*, so that they all start at the same instant (for benchmarks or tests):

```java
CountDownLatch start = new CountDownLatch(1);
for (int i = 0; i < 100; i++)
    executor.submit(() -> { start.await(); hammer(counter); });
start.countDown();          // all 100 threads released together
```

This is very useful in concurrency tests: it makes races far more likely, because all threads begin at the same instant.

### Why "never resets" matters

A latch is **single use**. After reaching zero it stays open, and later `await()` calls return at once. If you need a gate that closes again, ready for another round (e.g. step 6, simulations), use a **barrier** (a cyclic one) instead. A frequent beginner error is to try reusing a latch across rounds; the second round's waiters pass through immediately.

### Failure handling

- **A worker throws and never counts down:** the latch never opens; `await()` hangs. So **always count down in `finally`** and record the failure separately
- **Timeouts:** `await(timeout)` returns whether the count reached zero, so the main thread can give up and report which workers are missing
- **Partial results:** collect results in a thread-safe place (a queue, futures) and inspect failures after the latch opens

```java
if (!done.await(30, TimeUnit.SECONDS)) {
    throw new TimeoutException("workers still running: " + done.getCount());
}
```

### Latch versus join versus semaphore

| Tool | Waits for | Reusable? | Notes |
|---|---|---|---|
| `Thread.join()` | One specific thread to end | n/a | Needs a handle for each thread; no good for pooled tasks |
| **Latch / WaitGroup** | N *events* (not necessarily thread ends) | **No** | Count down from anywhere, even from a task, a callback or an event |
| `Semaphore(0)` + N acquires | N releases | Yes (by acquiring again) | More code; no "wait for zero" semantic for several waiters |
| `Future.result()` | One task's value | n/a | Carries a return value or exception |
| **Barrier** | N threads to *arrive* | **Yes** | Everybody waits for everyone |

Notice the difference from a barrier: in a latch, the **waiters and the counters are different parties** (workers count down, the main thread waits). In a barrier, **everyone is both** counting and waiting.

### Real-world uses

- **Application start-up:** wait for N services (database, cache, queue) to be ready before accepting traffic
- **Batch jobs:** fan out 1,000 tasks and wait for all to complete
- **Test harnesses:** release all threads together; wait for all to finish
- **Graceful shutdown:** wait for all in-flight requests to drain

### Reading the diagram

Three workers each point to the `barrier` box (`w1>gate`, `w2>gate`, `w3>gate`), and it points to `next phase` (`gate>next`). **Read it as: nothing passes to the next phase until all three arrows have arrived.** Say what the "next phase" would be in a service that starts three dependencies.

### What an interviewer will push on

*"How do you wait for several workers to finish?"* "A countdown latch, or in Go a WaitGroup: initialise it with N, each worker counts down in a finally block, and the coordinator waits until it reaches zero. It's single use. In Python I'd usually collect futures and wait on them."

*"What's a risk with a latch?"* "A worker that fails without counting down leaves the waiter hanging, so I count down in finally and use a timeout on the wait."

> **New words**
> - **Latch (`CountDownLatch`):** a one-shot gate that opens when its count hits zero.
> - **WaitGroup:** Go's equivalent: add, done, wait.
> - **Starting gun:** a latch that releases many threads at once.
> - **Fan-out / fan-in:** spreading work to many workers and gathering the results.
> - **Single-use:** can't be reset.

### Check yourself

**1. Why is `count_down()` called in `finally`?**
So a worker that fails still counts, and the latch can open instead of hanging forever.

**2. Why can't a latch be reused for a second round?**
Once open it stays open, so later waiters pass straight through.

## 6
### Barrier: wait for each other

A **barrier** is the reusable cousin of the latch, for threads that work in **phases**. The caption: *"All parties arrive, all leave, and the barrier is ready for the next round. Good for simulation steps."*

### The situation

Imagine a weather simulation that splits a map into three regions, one per thread. Each time step has two parts:

1. **Compute** the new state of my region, which needs the *old* state of the neighbouring regions
2. **Publish** my new state

If thread 1 races ahead and publishes before thread 2 has finished reading the old values, thread 2 computes from a **mix of old and new**: wrong. Every thread must finish computing step *k* before **any** begins step *k+1*. That's a barrier.

```
step k:   T1 compute ......│        │
          T2 compute ..........│    │  ← everyone waits here until the last arrives
          T3 compute ...│          │
                          └────────┘  barrier: all released together
step k+1: T1 ...            T2 ...             T3 ...
```

### Behaviour

- N threads call `barrier.wait()` when they finish a phase
- Each blocks until **all N** have arrived
- Then all are released together, and the barrier **resets automatically** for the next round (hence "cyclic")

```python
import threading

N = 3
barrier = threading.Barrier(N)

def worker(i):
    for step in range(100):
        compute(i, step)
        barrier.wait()                 # everyone finishes compute(step) before anyone moves on
        publish(i, step)
        barrier.wait()                 # everyone finishes publish before the next compute
```

Python's `threading.Barrier` also accepts an **action**: a function run by exactly one thread when the last one arrives, before release (handy for swapping buffers or merging results):

```python
barrier = threading.Barrier(N, action=swap_buffers)
```

Java: `CyclicBarrier(N, Runnable barrierAction)`; for a varying set of participants, `Phaser`. Go has no barrier type: use a `WaitGroup` per round, or channels.

### The picture

The three workers and the `barrier` box with arrows `w1>gate`, `w2>gate`, `w3>gate` and `gate>next`: **each arrow is a thread arriving; the right-hand arrow is the release.** That diagram suits both the latch and the barrier; the difference is whether the gate resets and who waits.

### A traced run

Three threads, per-round work times 10, 30 and 20 ms:

```
Round 1:  T1 arrives at t=10, T3 at t=20, T2 at t=30  → released at t=30 (the slowest)
Round 2:  starts at t=30 for all three; T1 finishes at 40, T3 at 50, T2 at 60 → released at t=60
Total after 2 rounds: 60 ms.   Each round's duration = the slowest thread.
```

The barrier makes the system run at the **speed of the slowest thread in each round**. Fast threads idle. So balance the work: if one region is 3× bigger, it dominates. This is the **straggler** problem.

### Broken barriers

What if one thread throws an exception and never arrives? The others would wait forever. Python's and Java's barriers handle this:

- A **timeout** on `wait(timeout=...)` raises `BrokenBarrierError` in everyone
- Calling `barrier.abort()` breaks it for all waiters
- A thread that dies and doesn't arrive can leave the barrier broken; the code should catch `BrokenBarrierError` and shut down cleanly

```python
try:
    barrier.wait(timeout=10)
except threading.BrokenBarrierError:
    log.error("a worker did not arrive; aborting this step")
    return
```

Once broken, the barrier is unusable until `reset()`; design so that a single failure stops the whole group in an orderly way.

### The number of parties is fixed

A `Barrier(3)` expects exactly three threads. If the number of participating threads can change (workers leaving at different times), use a **Phaser** (Java), or restructure: `asyncio` tasks with a gather per round, or a fork-join per phase with a thread pool: submit N tasks, wait for all (a latch each round), then submit the next round.

### Two-phase barrier: the "double wait"

In the example above there were **two** `wait()` calls per step. A common bug is to use only one, in a loop where each iteration both reads and writes shared data:

```
iteration k: read neighbours' values, write my value
```

With one barrier at the end of the iteration, a fast thread starts reading in k+1 **while a slow thread is still writing in k**, which means it can see a half-updated state. Either use two barriers (all read, then all write) or **double buffering**: read from buffer A while writing to buffer B, swap at the barrier.

```python
barrier = threading.Barrier(N, action=lambda: swap(A, B))     # swap buffers once per round
def worker(i):
    for step in range(steps):
        compute_from(A, writing_to=B, region=i)
        barrier.wait()                                         # swap happens, then all continue
```

### Where barriers are used

| Domain | Use |
|---|---|
| Scientific simulation, grids, N-body | Time steps |
| Parallel algorithms | Phases (e.g. parallel prefix sum, bulk-synchronous parallel / MapReduce stages) |
| GPU programming | `__syncthreads()` in CUDA is a barrier among threads of a block |
| Games | Physics step then render step |
| Testing | Aligning threads at exact points to provoke races |
| Distributed training | All workers sync gradients each step (an "all-reduce" barrier) |

### Barrier versus latch, side by side

| | Latch | Barrier |
|---|---|---|
| Who waits | The waiters (often one coordinator) | **Every** party |
| Who counts | Any thread, any number of times | Each party **once per round** |
| Reusable | **No** | **Yes** (cyclic) |
| Typical shape | "Wait for all workers to finish" | "Everyone sync, then continue together" |

### Reading the diagram

The three worker arrows converge on the `barrier`, and one arrow leaves to `next phase`. **In a cyclic barrier, another arrow would return from `next phase` back to the workers, for the next round.** Say what the total time for two rounds would be if thread times were 5, 15 and 25 ms in both rounds.

### What an interviewer will push on

*"What is a barrier and when would you use one?"* "A synchronisation point where each of N threads waits until all have arrived, then all proceed together, and it resets for the next round. It suits phased computations such as simulation steps, where nobody may start step k+1 until everyone has finished step k."

*"What goes wrong if one thread fails?"* "The others wait forever unless the barrier has a timeout or is aborted, which raises a broken-barrier error in all waiters, so I handle that and stop the group cleanly."

> **New words**
> - **Barrier:** a meeting point where all parties wait for each other.
> - **Cyclic barrier:** one that resets automatically after each round.
> - **Phase (step, superstep):** one round of a phased computation.
> - **Straggler:** the slowest thread, which sets the pace.
> - **Phaser:** a barrier whose set of parties can change.
> - **Double buffering:** reading from one copy while writing another, swapping per round.
> - **`BrokenBarrierError`:** raised when a barrier is aborted or times out.

### Check yourself

**1. With thread times 5, 15 and 25 ms per round, how long does one round take?**
25 ms, the slowest thread's time, because everyone waits for it.

**2. Why is one barrier per loop iteration often not enough?**
A fast thread could read shared data while a slow thread is still writing for the previous iteration; use two barriers or double buffering.

## 7
### Choose: which tool

You now have four tools that look alike and are easy to confuse. The caption's one-line rule: *"Capacity: semaphore. Completion: latch or wait group. Phases: barrier. Mutual exclusion: mutex."*

### The decision table

| You want to... | Reach for | Why |
|---|---|---|
| Let **only one** thread into a section / protect data | **Mutex** | One owner; guards an invariant |
| Let **at most N** threads use a resource | **Semaphore** (N permits) | Capacity limit |
| **Wait until N things have finished** (once) | **Latch / WaitGroup** | One-shot completion |
| Make **N threads wait for each other**, repeatedly, in rounds | **Barrier** | Phased progress |
| Make **B run after A** (one event) | **Semaphore(0)**, Event, Future | Signalling |
| Wait until **some state** becomes true | **Condition variable** | Predicate with a lock |
| **Hand data** from producers to consumers | **Queue** | Signal and data together |
| **One value** produced later | **Future / promise** | Result or exception |

The diagram in this step shows all of them at once: `worker 1`, `worker 2`, `worker 3`, the `semaphore(3 permits)` and `database` on one side (capacity), and the `barrier` and `next phase` on the other (phases), with arrows `w1>gate`, `w2>gate`, `w3>gate`, `gate>next`.

### Four short scenarios

**1. A web service calls a payment API that allows 10 concurrent requests.**
→ **Semaphore(10)** around the call. Capacity.

**2. A batch job splits a file into 50 chunks processed on a thread pool; the main thread then writes a summary.**
→ **Latch / WaitGroup (50)**, or wait on the futures. Completion.

**3. A parallel matrix algorithm has 8 threads; each step needs all threads to finish before the next starts.**
→ **Barrier(8)**. Phases.

**4. An in-memory account balance updated by many threads.**
→ **Mutex** (or an atomic if it's a single counter). Mutual exclusion.

### Common confusions

- **Semaphore(1) vs mutex.** Same exclusion, but the mutex has an owner and is released by the holder (and may be reentrant); a semaphore doesn't, and can be released by anyone. Prefer a mutex for exclusion
- **Latch vs barrier.** A latch is single-use, with workers counting down and others waiting; a barrier is reusable, with every party both arriving and waiting
- **Semaphore vs thread pool.** A pool caps threads; a semaphore caps entry to a section
- **Semaphore vs condition variable.** A semaphore remembers signals (a count); a condition variable doesn't, and always needs a predicate and a lock
- **Event vs latch(1).** Nearly the same: a flag that opens once for all waiters

### Properties side by side

| Tool | Holds a count? | Owner? | Reusable? | Blocks until |
|---|---|---|---|---|
| Mutex | No (locked/unlocked; reentrant: depth) | **Yes** | Yes | Lock is free |
| Semaphore | **Yes** (permits) | No | Yes | A permit is available |
| Latch | Yes (down to zero) | No | **No** | Count reaches zero |
| Barrier | Yes (arrivals this round) | No | **Yes** | All parties have arrived |
| Event | A flag | No | Can `clear()` | Flag is set |
| Condition | No | Uses a lock | Yes | Notified (recheck predicate) |

### Build one from another (a good interview exercise)

- A **mutex** = `Semaphore(1)` (without ownership)
- A **latch** = a counter + a condition (`notify_all` at zero)
- A **barrier** = a counter + a generation number + a condition (the generation avoids a fast thread re-entering the next round and being confused with the previous round's waiters)
- A **semaphore** = a counter + a condition (`while count == 0: wait()`; `count -= 1`)

```python
class Semaphore:
    def __init__(self, n):
        self._n, self._cond = n, threading.Condition()
    def acquire(self):
        with self._cond:
            while self._n == 0:
                self._cond.wait()
            self._n -= 1
    def release(self):
        with self._cond:
            self._n += 1
            self._cond.notify()
```

That small class shows how everything in this family sits on the lock + condition foundation.

### Pitfalls shared by all of them

| Pitfall | Applies to | Mitigation |
|---|---|---|
| Forgetting to release or count down on error | Semaphore, latch | `with` / `finally` / `defer` |
| Waiting forever | All | Timeouts; log which resource is awaited |
| Deadlock by ordering | Mutexes, semaphores acquired in different orders | One global order |
| Over-limit from extra release | Semaphore | Bounded semaphore |
| Reusing a one-shot tool | Latch | Use a barrier or a new latch per round |
| Missing a party | Barrier | Timeouts; abort; handle broken-barrier |
| Holding one while waiting on another | All | Don't hold locks across waits |

### In async code

The same names exist for coroutines: `asyncio.Semaphore`, `asyncio.Event`, `asyncio.Barrier` (Python 3.11+), `asyncio.gather` (completion), `asyncio.Lock`. They suspend **tasks** (a cheap await) instead of blocking OS threads, and are not thread-safe across threads. Mention it if the interviewer's system is async (see the async lesson).

### The whole answer, in one minute

> "A semaphore is a counter of permits: acquire waits when none are free, release returns one. Starting it at N limits concurrency to what a resource handles well, such as three database connections; starting at zero makes it a signal, so B runs after A, and unlike a condition variable it remembers a signal sent early. The classic bug is a leak: an error path that skips release shrinks the pool until everything hangs, so I acquire just before a try and release in finally, use a bounded semaphore and a metric of permits in use. A latch, or WaitGroup, waits for N events once, with workers counting down in finally; a barrier makes N threads wait for each other and resets for the next round, good for simulation steps, with the slowest thread setting the pace. So: capacity, semaphore; completion, latch; phases, barrier; mutual exclusion, mutex."

### Reading the diagram

The final diagram merges both halves: workers through a `semaphore(3 permits)` to the `database`, and workers through a `barrier` to the `next phase`. **Each box is one of the four questions: how many at once, are we all done, are we all here, only one?** Pick one of your own services and say which box it needs at each of its stages.

### What an interviewer will push on

*"Which primitive for which job?"* "A mutex for exclusive access to data, a semaphore to cap how many threads use a resource, a latch or wait group to wait once for N completions, a barrier to synchronise threads repeatedly in phases, a condition variable to wait on a state predicate, and a queue to hand over data."

*"Implement a semaphore using a mutex and a condition variable."* "A counter guarded by the lock. Acquire waits in a while loop until the count is positive, then decrements. Release increments and notifies one waiter."

*"What's the difference between a latch and a barrier?"* "A latch is single use: some threads count down, others wait, and once open it stays open. A barrier is reusable: every party arrives and waits for all the others, then it resets for the next round."

> **New words**
> - **Capacity:** how many may use a resource at once.
> - **Completion:** all of a set of tasks having finished.
> - **Generation (barrier):** a counter that distinguishes one round from the next.
> - **Composition root of primitives:** the idea that all of these are built from a lock and a condition.
> - **Gather (`asyncio.gather`):** wait for several coroutines to finish.

### Check yourself

**1. Which tool for "at most 10 concurrent calls to a partner API"?**
A semaphore with 10 permits.

**2. Which tool for "50 chunk tasks done, then write the summary"?**
A latch or wait group (or waiting on the futures).

**3. Which tool for "all threads sync after each simulation step"?**
A barrier.
