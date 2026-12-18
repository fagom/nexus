## 1
### Cheap: one per task

Picture a **call centre**. The old model: each caller gets a dedicated agent with a full desk, a computer and a phone. When the caller says "hold on, I'm looking for my account number", the agent sits idle with the expensive desk occupied. With 10,000 simultaneous callers you'd need 10,000 desks, which you can't afford, so callers wait outside. The new model: a *small* team of real desks, and each caller gets a cheap virtual "slot". When a caller pauses, their slot is set aside and the desk immediately serves someone else. **Virtual threads** (Java 21, JEP 444) are those slots: threads that cost almost nothing, so you can use one per task even for hundreds of thousands of tasks.

The caption: *"Creating a virtual thread costs little."* The picture shows one box: `100k requests (waiting)`.

### The problem they solve

From the earlier lessons: a **platform thread** is an operating-system thread: ~1 MB of stack reserved, 50–100 µs to create, microseconds to switch, and a practical limit of a few thousand. A typical service call is mostly waiting (a database query, a remote HTTP call), the thread parked doing nothing for 90–99% of its life. To serve 20,000 concurrent requests that each wait 200 ms, thread-per-request needs 20,000 platform threads (~20 GB of stacks): impossible, so engineers moved to **asynchronous** styles (callbacks, `CompletableFuture`, reactive streams), which scale but make code harder to write, read, debug and profile (stack traces fragment, exceptions cross threads, thread-locals break).

Virtual threads give the scalability of async with the **simplicity of blocking code**:

```java
// ordinary, readable, blocking code...
String handle(Request r) {
    var user = userClient.fetch(r.userId());          // blocks (waits for network)
    var orders = orderClient.recent(user.id());       // blocks
    return render(user, orders);
}
// ...running on a virtual thread scales to 100,000 concurrent requests
```

### Creating them

```java
Thread vt = Thread.ofVirtual().name("req-", 0).start(() -> handle(request));       // one virtual thread
Thread.startVirtualThread(() -> handle(request));                                  // shortcut

try (ExecutorService exec = Executors.newVirtualThreadPerTaskExecutor()) {          // a NEW virtual thread per task
    for (Request r : requests) exec.submit(() -> handle(r));
}                                                                                    // close() waits for all tasks
```

Important: it's an executor **without a pool**. You do not pool virtual threads: they are so cheap that pooling them only adds a queue and a bottleneck. (Pool *scarce resources*, such as connections, instead: step 3.) Spring Boot 3.2+ enables them with `spring.threads.virtual.enabled=true`, making each request run on its own virtual thread; Tomcat and Jetty offer the same.

### How cheap?

| | Platform thread | Virtual thread |
|---|---|---|
| Stack | ~1 MB reserved up front | Starts at a few hundred bytes; the stack is stored on the **heap**, grows and shrinks as needed |
| Creation | ~50–100 µs | ~1 µs or less |
| Memory per thread | ~1 MB | ~1 KB typical when parked |
| Practical count | Thousands | **Millions** (e.g. 1 million parked virtual threads ≈ 1 GB) |
| Scheduling | The OS | The JVM (a work-stealing `ForkJoinPool` of **carrier** threads) |
| Context switch | Kernel, microseconds | In user space, around a hundred nanoseconds |

A simple experiment, 100,000 tasks that each sleep one second:

```java
try (var exec = Executors.newVirtualThreadPerTaskExecutor()) {
    IntStream.range(0, 100_000).forEach(i -> exec.submit(() -> { Thread.sleep(Duration.ofSeconds(1)); return i; }));
}   // finishes in about 1-2 seconds total
```

With platform threads the same code would crash with `OutOfMemoryError: unable to create native thread` or take minutes using a pool of 200 (100,000 ÷ 200 × 1 s ≈ 500 s).

### The mental model change

For platform threads, **threads are scarce** so you pool them and bound them. With virtual threads, **threads are abundant**: you write "one thread per task" again, which maps directly to "one request, one thread, one stack trace" (easy debugging, thread dumps that follow the logic, `try/finally`, ordinary exceptions, `ThreadLocal` for request context). Scarcity moves to the **resources** the threads use: database connections, rate-limited APIs, memory, CPU.

### What they don't do

Be precise (a favourite interview topic):

1. **They don't make code run faster.** A virtual thread computing for 1 s still takes 1 s. They improve **throughput for tasks that mostly wait**
2. **They don't help CPU-bound work.** If all cores are busy computing, more threads add nothing; use a pool sized to the cores, or parallel streams where suitable
3. **They don't remove the need for thread safety.** Shared mutable state still needs locks, atomics and the memory model
4. **They don't remove downstream limits:** the database still allows 50 connections (step 3)
5. **They aren't a replacement for reactive pipelines** in every case (backpressure and streaming semantics remain useful there)

### Rule of thumb: when they pay off

Concurrency follows Little's Law: `L = λ × W`. A service handling 500 requests/s that each spend 200 ms mostly waiting has about `500 × 0.2 = 100` requests in flight, which a few hundred platform threads handle fine. At 20,000 requests/s, or when each request fans out into ten outbound calls, or when clients hold connections open for seconds, the in-flight count reaches tens of thousands. That is where thread-per-task with platform threads breaks, and where virtual threads pay off. Note that CPU is a separate limit: if each request needs 2 ms of CPU, 20,000 requests/s needs 40 cores no matter how many threads exist.

### Reading the diagram

One box: `100k requests (waiting)`. **A hundred thousand requests are all in flight at once, nearly all of them waiting on a network or database; only a handful need a CPU at any instant.** Say what limits throughput once each of those requests has its own virtual thread.

### What an interviewer will push on

*"What are virtual threads and why do they matter?"* "Lightweight threads managed by the JVM, with heap-allocated stacks that cost around a kilobyte, so you can run one per task, even millions, using simple blocking code. They give async-level scalability for I/O-bound workloads without callbacks or reactive code."

*"Do virtual threads make my code faster?"* "No. They raise throughput for I/O-bound work by letting many tasks wait cheaply, but a CPU-bound task takes just as long, and they don't remove downstream limits or the need for thread safety."

> **New words**
> - **Virtual thread:** a JVM-managed lightweight thread (Java 21).
> - **Platform thread:** a thread backed one-to-one by an OS thread.
> - **Carrier thread:** a platform thread that runs virtual threads.
> - **Thread-per-request:** one thread for each incoming request.
> - **Reactive / asynchronous style:** callbacks instead of blocking.
> - **`newVirtualThreadPerTaskExecutor`:** an executor creating a virtual thread per task.
> - **Throughput:** requests completed per second.

### Check yourself

**1. Should you pool virtual threads?**
No: they're cheap, so create one per task and pool scarce resources instead.

**2. Do virtual threads help a CPU-bound workload?**
No: the cores are the limit, not the number of threads.

## 2
### Unmount: waiting is free-ish

How the trick works. The caption: *"When it blocks on I/O the carrier runs another."* The picture adds `virtual threads (one each)` and `carriers (few cores)`: `100k requests → virtual threads → carriers`.

### Mounting and unmounting

The JVM runs virtual threads on a small pool of **carrier threads** (platform threads), by default about one per CPU core (`jdk.virtualThreadScheduler.parallelism`). A virtual thread is **mounted** on a carrier while it runs and **unmounted** when it blocks:

```
1. Virtual thread V1 runs on carrier C1, executing handle(request).
2. V1 calls socket.read(): data isn't there yet.
3. The JDK's I/O code parks V1: its stack is copied from the carrier to the heap (a "continuation").
4. Carrier C1 is immediately free and mounts V2.
5. When the data arrives, V1 is made runnable again; some carrier mounts it and its stack is restored.
6. V1 continues from exactly where it stopped, as if nothing happened.
```

While V1 is parked, it consumes **no carrier thread and no CPU**, only a kilobyte or so of heap for its saved stack. With 8 carriers and 100,000 parked virtual threads, the 8 carriers are busy running whichever virtual threads currently have something to compute.

```
carriers:        C1 ──V1──┐ V7 ───V3──     C2 ──V2── V9 ──V4──   ...   (8 of them)
parked on heap:  V5 V6 V8 V10 ...  (100,000 of them, each just a saved stack)
```

### Which blocking calls cooperate

The JDK was retrofitted so common blocking operations **unmount** instead of blocking the carrier:

- Network I/O (`Socket`, `HttpClient`, NIO channels), `Thread.sleep`, `join`
- `java.util.concurrent` locks and queues (`ReentrantLock`, `BlockingQueue`, `Semaphore`, `CompletableFuture.get`)
- `Process` I/O and many other JDK internals

File I/O is the exception on most platforms: a blocking file read can pin the carrier, so the scheduler may **temporarily add a carrier** to compensate. For database access, use a driver built on those JDK primitives (modern JDBC drivers are being adapted; check the driver's notes).

### Pinning: the pitfall

A virtual thread is **pinned** to its carrier when it can't unmount, so while it blocks it also **blocks the carrier**. Two main causes:

1. **Blocking inside a `synchronized` block** (through Java 23; JEP 491 removes this restriction in Java 24)

```java
synchronized (lock) {
    var data = client.fetch(url);        // blocks while holding a monitor → the carrier is pinned for the duration
}
```

2. **Native frames:** a blocking call made through JNI or a foreign function on the stack

With only ~8 carriers, if eight virtual threads pin themselves on slow calls, **the whole scheduler is blocked**: the other 99,992 virtual threads can't run. It looks like a mysterious freeze, with throughput collapsing and a deadlock-like silence.

Detect and fix:

```
-Djdk.tracePinnedThreads=full         # prints a stack trace when a virtual thread blocks while pinned
JFR event: jdk.VirtualThreadPinned    # recorded when pinning exceeds a threshold (20 ms default)
```

- Replace `synchronized` around blocking calls with `ReentrantLock`: it parks cooperatively
- Keep `synchronized` blocks short and non-blocking (they're still fine for quick in-memory updates)
- Upgrade libraries that hold monitors during I/O (older JDBC drivers, some connection pools)
- On Java 24+, `synchronized` no longer pins, but native-frame pinning remains

```java
// ✗ pinning on Java 21-23
synchronized (this) { conn.query(sql); }
// ✓
lock.lock();
try { conn.query(sql); } finally { lock.unlock(); }
```

### Other behaviours worth knowing

| Topic | Detail |
|---|---|
| **Thread dumps** | `jcmd <pid> Thread.dump_to_file -format=json file.json` includes virtual threads; plain `jstack` shows only platform threads |
| **Daemon** | Virtual threads are always daemon threads: they don't keep the JVM alive |
| **Priority** | Fixed at normal; no priority scheduling |
| **`ThreadLocal`** | Works, but with a million threads each holding a large thread-local object memory balloons; prefer passing context explicitly or `ScopedValue` (preview in 21, designed for this) |
| **Preemption** | **Not time-sliced**: a virtual thread yields only when it blocks. A CPU-bound virtual thread hogging a carrier delays others; keep long computations on a bounded platform-thread pool |
| **Stack depth** | Limited by max stack size like any thread; deep recursion still overflows |
| **Debugging/profiling** | Works with standard tools, stack traces are intact and readable (a big win over async chains) |
| **Cancellation** | `interrupt()` works as for platform threads, causing `InterruptedException` in blocking calls |

### Compared with other models

| Model | Threads | Code style | Strengths | Weaknesses |
|---|---|---|---|---|
| Thread per request (platform) | Few thousand max | Blocking | Simple | Thread-count ceiling |
| Pooled threads + queue | Bounded | Blocking | Predictable | Queue latency, head-of-line blocking |
| `CompletableFuture` / callbacks | Few | Async chains | Scales | Hard to read/debug, context loss |
| Reactive (Reactor, RxJava, WebFlux) | Few (event loop) | Streams, operators | Scales, backpressure | Steep learning curve, viral APIs, fragmented stacks |
| **Virtual threads** | Millions | **Blocking** | Scales and stays readable | Pinning pitfalls, CPU-bound work still needs cores, resource limits move elsewhere |
| Go goroutines / Kotlin coroutines | Millions | Blocking-looking | Same idea | Different runtimes |

Virtual threads are Java's answer to goroutines: the same idea of cheap, runtime-scheduled threads.

### Reading the diagram

Three boxes: `100k requests (waiting)`, `virtual threads (one each)` and `carriers (few cores)`. **The middle box is the translation layer: many cheap threads on top, a few real ones underneath, with the arrow to the carriers used only while a virtual thread has actual work to compute.** Say what happens to the carrier when a virtual thread blocks inside a `synchronized` block on Java 21.

### What an interviewer will push on

*"How do virtual threads scale?"* "The JVM runs them on a few carrier threads. When a virtual thread hits a blocking operation such as network I/O or a lock, its stack is saved to the heap and the carrier moves on to another virtual thread; when the I/O completes, it's resumed. Parked threads consume memory but no CPU or OS thread."

*"What is pinning?"* "A virtual thread that can't unmount, such as when blocking inside a `synchronized` block on Java 21 to 23 or in native code, holds its carrier while it waits. A few pinned threads can exhaust the small carrier pool and stall everything, so I use `ReentrantLock`, keep synchronized sections short, and check with `jdk.tracePinnedThreads` or the JFR pinning event."

> **New words**
> - **Carrier thread:** the platform thread currently running a virtual thread.
> - **Mount / unmount:** attaching to / detaching from a carrier.
> - **Continuation:** a saved, resumable stack.
> - **Pinning:** a virtual thread stuck to its carrier while blocked.
> - **`ScopedValue`:** an immutable, scoped alternative to thread-locals.
> - **Preemption:** forcibly pausing a running thread.
> - **JFR:** Java Flight Recorder, the built-in profiler.
> - **Goroutine:** Go's equivalent of a virtual thread.

### Check yourself

**1. What happens to a virtual thread's stack when it blocks on a socket read?**
It is saved to the heap and the carrier runs another virtual thread.

**2. Name a fix for pinning caused by `synchronized` on Java 21.**
Use `ReentrantLock` instead, or avoid blocking while holding the monitor.

## 3
### Limit: guard the scarce thing

The catch of unlimited threads. The caption: *"Use a semaphore for connections or a downstream quota."* The picture's last box: `connections (the real limit)`.

### Moving the bottleneck

A pool of 200 platform threads used to be an accidental **rate limiter**: at most 200 concurrent database calls, whether you wanted that or not. Switch to virtual threads and that limit vanishes:

```
Before:  requests → pool of 200 threads → 200 concurrent DB calls  (queue absorbs the rest)
After:   100,000 requests → 100,000 virtual threads → 100,000 concurrent DB calls  ✗✗✗
```

The database has, say, a connection pool of 30. The other 99,970 virtual threads simply **wait for a connection**: harmless memory-wise, but every one of them is also holding a request open, a socket, buffers, and its caller's patience. Worse, downstream services without a limit get hit by tens of thousands of simultaneous calls, collapse, and your retries make it worse. **Unlimited concurrency isn't throughput; it's an overload generator.**

The rule: *don't limit threads; limit the thing the threads use.*

### Semaphores: limiting concurrent access

A `Semaphore` holds a number of **permits**; a thread must acquire one to proceed and returns it when done:

```java
private final Semaphore dbPermits = new Semaphore(30);             // matches the connection pool size

String loadUser(long id) throws InterruptedException {
    if (!dbPermits.tryAcquire(200, TimeUnit.MILLISECONDS)) {      // wait briefly; don't queue forever
        throw new ServiceBusyException("database saturated");       // fast, explicit rejection (executors lesson)
    }
    try {
        return repository.find(id);                                // at most 30 threads here at once
    } finally {
        dbPermits.release();                                        // always release
    }
}
```

Virtual threads waiting on `Semaphore.acquire` park cheaply (they unmount), so thousands can wait with negligible overhead, unlike platform threads where every waiter costs a megabyte. A semaphore is the virtual-thread-era replacement for "pool size = concurrency limit".

### Which resources need a guard

| Scarce resource | Guard |
|---|---|
| **Database connections** | The connection pool itself (HikariCP `maximumPoolSize`) *is* the limit; threads block on `getConnection()`. Keep the **acquire timeout** short (e.g. 250 ms–2 s) so waiters fail fast |
| **Remote APIs with quotas** | `Semaphore` for concurrency; a rate limiter (Resilience4j `RateLimiter`, token bucket) for requests per second |
| **Third-party service you can overwhelm** | Bulkhead (semaphore) + circuit breaker per dependency |
| **Memory-heavy tasks** | Semaphore sized so `permits × memory per task` fits in the heap |
| **CPU-heavy tasks** | A bounded platform-thread pool sized to cores |
| **File handles, sockets** | OS limits (`ulimit -n`), pooled clients |
| **Ordering requirements** | Single-thread executor or a per-key lock |

Sizing by Little's Law: a database with 30 connections and a 10 ms average query supports about `30 / 0.010 = 3,000` queries per second. More concurrency than 30 doesn't raise that; it only lengthens the wait. A request that needs 3 queries serially supports ~1,000 requests/s per instance, and beyond that, requests must be **rejected or queued with a deadline**, not accepted unboundedly.

### Admission control at the front door

Limit **in-flight requests**, not only downstream calls:

```java
private final Semaphore inFlight = new Semaphore(2_000);           // server-wide cap on concurrent requests

Response handle(Request r) {
    if (!inFlight.tryAcquire()) return Response.status(503).header("Retry-After", "1").build();     // shed load instantly
    try { return process(r); } finally { inFlight.release(); }
}
```

With platform threads the pool and its queue did this implicitly; with virtual threads you add it **explicitly**. Combine with timeouts on each outbound call and an overall request deadline.

### Structured concurrency and scoped values (preview in Java 21)

Two companion APIs, designed for the virtual-thread world:

```java
try (var scope = new StructuredTaskScope.ShutdownOnFailure()) {          // the tasks are children of this scope
    Subtask<User> user = scope.fork(() -> userClient.fetch(id));
    Subtask<List<Order>> orders = scope.fork(() -> orderClient.recent(id));
    scope.join().throwIfFailed();                                          // wait; if one fails, the sibling is cancelled
    return new Page(user.get(), orders.get());
}   // leaving the block guarantees no child outlives it (no leaked threads)
```

- **`StructuredTaskScope`:** forked subtasks live and die with their scope: failure or deadline cancels siblings, and no thread leaks. This fixes the weakness of `CompletableFuture` (orphaned work after a timeout)
- **`ScopedValue`:** immutable per-scope context (user, trace id) shared with child tasks cheaply, replacing `ThreadLocal` for request data

Check the status in your JDK version: these were previews through JDK 21–25 and may have changed shape.

### Migrating an existing service: a checklist

1. **Upgrade to Java 21+** and the framework version supporting virtual threads (Spring Boot 3.2+)
2. **Remove thread-pool sizing as a concurrency control**; replace with explicit semaphores/rate limiters/bulkheads and connection pool sizes
3. **Keep a bounded platform pool for CPU-bound work**
4. **Hunt for pinning:** `-Djdk.tracePinnedThreads=full` under load; replace blocking `synchronized`; upgrade drivers
5. **Audit `ThreadLocal` use** (heavy objects, caches per thread)
6. **Timeouts everywhere:** with abundant threads, a hung dependency now accumulates *hundreds of thousands* of stuck requests instead of 200
7. **Load test** against realistic dependency limits; watch connection-pool wait times, in-flight count, p99, heap
8. **Observability:** thread dumps in JSON, JFR, metrics for in-flight requests and permit waits
9. **Don't pool virtual threads** and don't cache them in `ThreadLocal`-style structures
10. **Roll out gradually** (one service or endpoint, canary) and compare latency and throughput

### When not to switch

- Mostly CPU-bound services (image processing, encoding): nothing to gain
- A service already well-served by a few hundred platform threads and a bounded queue: the migration offers little
- Code depending heavily on libraries that pin or use thread-affinity tricks
- Reactive code already working well with backpressure requirements (streaming pipelines)

### The whole answer, in one minute

> "Virtual threads are cheap, JVM-scheduled threads with heap-allocated stacks, so I can use one per task, even a million, with plain blocking code, giving the scalability of async without callbacks. When a virtual thread blocks on I/O, a lock or a sleep, it unmounts: its stack is saved and its carrier thread, about one per core, runs another virtual thread, so waiting is almost free. They help I/O-bound workloads, not CPU-bound ones, and don't make single tasks faster. The pitfalls are pinning, blocking inside `synchronized` on Java 21 to 23 or in native code, which can starve the small carrier pool, so I use `ReentrantLock` and check `jdk.tracePinnedThreads`; and long CPU loops aren't preempted. Because threads are no longer scarce, the limit moves to the resources they use: I guard connections, rate-limited APIs and memory with semaphores, bulkheads and sized connection pools, set timeouts everywhere, cap in-flight requests, and shed load explicitly instead of letting a hundred thousand waiters overwhelm a database of thirty connections."

### Reading the diagram

Four boxes: `100k requests (waiting)`, `virtual threads (one each)`, `carriers (few cores)` and `connections (the real limit)`. **The last box is the narrowest of all: 100,000 threads are abundant, but only a few dozen database connections exist, so the semaphore sits there and decides who proceeds.** Say what limit you would put on concurrent calls to a partner API that allows 50 at a time.

### What an interviewer will push on

*"Once threads are cheap, what do you limit?"* "The scarce resources they consume: database connections, quota-limited APIs, memory and CPU. I use semaphores or bulkheads sized to those limits, connection pools with short acquire timeouts, and an in-flight request cap with fast rejection, because the old thread-pool size used to do that implicitly."

*"When would you not use virtual threads?"* "For CPU-bound work, where cores are the limit; when existing bounded pools already meet the load; with libraries that pin carriers; or in reactive pipelines relying on backpressure. And I'd migrate gradually, load testing against realistic downstream limits."

> **New words**
> - **Semaphore:** a counter of permits limiting concurrent access.
> - **Permit:** the right to proceed, returned after use.
> - **Bulkhead:** a per-dependency concurrency limit.
> - **Admission control:** limiting work accepted into the system.
> - **`StructuredTaskScope`:** a scope whose child tasks can't outlive it.
> - **Rate limiter / token bucket:** limiting requests per second.
> - **HikariCP:** a widely used JDBC connection pool.
> - **Canary release:** rolling out to a small share first.

### Check yourself

**1. A database allows 30 connections; why doesn't 100,000 virtual threads raise throughput?**
Only 30 can use the database at once; extra concurrency just lengthens waits and risks overload.

**2. What replaces the "pool size as a limit" with virtual threads?**
Explicit semaphores, bulkheads and sized connection pools, plus an in-flight request cap.
