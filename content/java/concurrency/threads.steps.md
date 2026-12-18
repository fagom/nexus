## 1
### Start: work in parallel

Think of a **kitchen in a busy Mumbai restaurant**. One cook can only do one thing at a time: chop, then fry, then plate. Hire three cooks and the chopping, frying and plating happen at once, but now they share one stove and one pantry, they need to hand dishes to each other, and each cook costs a salary. A **thread** is a cook: an independent line of execution inside your program, with its own notebook of "what I'm doing right now" but sharing the kitchen (memory) with every other cook.

The caption: *"A thread runs its own stack of calls."* The picture shows one box: `main (starts)`.

### What a thread really is

Every Java program begins with one thread, `main`. A thread owns:

- A **call stack**: the chain of method calls in progress and their local variables (typically reserved at **512 KB–1 MB** of address space per platform thread, set by `-Xss`)
- A **program counter**: which instruction it will run next
- Its own scheduling state (running, ready, blocked)

All threads in a process **share the heap**: every object, every static field. That sharing makes threads powerful (cheap communication) and dangerous (two cooks reaching for the same pan), which the next lessons deal with.

```
Process (the restaurant)
 ├── Heap: objects, statics ─── shared by all threads
 ├── Thread main    [own stack: main() → service() → ...]
 ├── Thread worker1 [own stack: run() → compute() → ...]
 └── Thread worker2 [own stack: ...]
```

### Starting threads

```java
Thread t = new Thread(() -> System.out.println("hello from " + Thread.currentThread().getName()));
t.start();                                   // creates the OS thread and runs the lambda on it
System.out.println("main continues");        // runs at the same time as the new thread
```

Two rules people get wrong:

1. **`start()`, not `run()`.** Calling `t.run()` simply executes the code on the *current* thread like any method: no new thread. `start()` asks the operating system to create one.
2. **A thread can be started only once.** A second `start()` throws `IllegalThreadStateException`.

The output order of "hello" and "main continues" is **not defined**: it may differ every run. That uncertainty is the defining feature of concurrent code.

Ways to describe the work: pass a `Runnable` (no result, can't throw checked exceptions) or use an executor with a `Callable<V>` (returns a value, may throw), which the later lessons cover. Don't subclass `Thread` just to override `run()`; pass behaviour in instead.

### How threads are scheduled

A machine with 8 cores can truly run 8 threads at the same instant. With 200 threads, the operating system's **scheduler** rotates them on and off the cores: each runs for a **time slice** (a few milliseconds), is paused, and another takes over. A **context switch** saves one thread's registers and loads another's, costing roughly **1–10 µs** directly plus the cooler CPU caches the next thread finds (the real, larger cost).

States of a platform thread:

```
NEW → RUNNABLE ⇄ (running on a core)
          ↓            ↑
       BLOCKED / WAITING / TIMED_WAITING   (lock, join, sleep, I/O, wait())
          ↓
      TERMINATED
```

You can't control the scheduling order. Never write code that *depends* on which thread runs first, or for how long (`Thread.sleep` to "let the other thread finish" is a bug in disguise).

### Why threads are not free

| Cost | Rough size |
|---|---|
| Memory for the stack | ~1 MB reserved per thread (committed as used; ~100–200 KB typically touched) |
| Creation | ~50–100 µs (OS call) |
| Context switch | 1–10 µs plus cache misses |
| Scheduler overhead | Grows with the number of runnable threads |
| Practical limit | A few thousand platform threads per JVM before memory and scheduling hurt; 10,000+ is usually a design problem |

A server that creates **one thread per request** works at 100 requests, struggles at 5,000 simultaneous requests (5 GB of stacks, constant switching) and falls over at 50,000. This is the pressure behind thread pools (a later lesson) and virtual threads (the last lesson of this module).

### Useful `Thread` facts

```java
Thread.currentThread().getName();            // "main", "Thread-0", "pool-1-thread-3"
t.setName("invoice-sync");                    // name your threads: stack dumps become readable
t.setDaemon(true);                            // a daemon thread doesn't keep the JVM alive
Thread.currentThread().getId();               // or threadId() (Java 19+)
t.setUncaughtExceptionHandler((th, ex) -> log.error("thread {} died", th.getName(), ex));
```

- **Daemon threads** (garbage collector, timers) are background helpers; the JVM exits when only daemons remain. Non-daemon threads keep the program alive until they finish.
- **Uncaught exceptions** kill only the thread they happen on, silently printing a stack trace to stderr unless you set a handler. A worker thread that dies quietly is a classic production mystery: set a handler or use an executor and inspect the `Future`.
- **Thread priorities** exist but are mostly ignored by modern schedulers; don't use them for correctness.
- **ThreadLocal** gives each thread its own copy of a variable (per-request context, date formatters). Clear it when done, especially in pools, or values leak to the next task.

### When to use threads at all

| Situation | Why threads help |
|---|---|
| Waiting on I/O (network, disk, database) | While one thread waits, others work |
| CPU-heavy work and multiple cores | Split across cores for real speed-up |
| Keeping a UI/event loop responsive | Long work off the main thread |
| Independent background tasks | Heartbeats, cache refresh, flushing |

When not: tiny tasks (the overhead dominates), or work that is inherently sequential. Amdahl's law: if 20% of a job can't be parallelised, the best possible speed-up is 5×, however many cores you add.

### Reading the diagram

One box: `main (starts)`. **`main` is the first thread; every other thread begins when some existing thread calls `start()`, and from then on both run independently.** Say what happens if `main` calls `t.run()` instead of `t.start()`.

### What an interviewer will push on

*"What is the difference between `start()` and `run()`?"* "`start()` creates a new operating-system thread that then executes `run()`; calling `run()` directly just runs the code on the current thread with no concurrency."

*"Why not create a thread per request?"* "Each platform thread reserves roughly a megabyte of stack and costs time to create and context-switch, so thousands of them exhaust memory and thrash the scheduler. Pools bound the count; virtual threads make per-task threads cheap."

> **New words**
> - **Thread:** an independent line of execution within a process.
> - **Call stack:** the active method calls and their locals.
> - **Scheduler:** the OS component choosing which thread runs.
> - **Context switch:** switching a core from one thread to another.
> - **Daemon thread:** a background thread that doesn't block JVM exit.
> - **Time slice:** the interval a thread runs before being paused.
> - **`ThreadLocal`:** a per-thread copy of a variable.
> - **Amdahl's law:** the sequential part limits parallel speed-up.

### Check yourself

**1. What do all threads of a process share, and what is private to each?**
They share the heap (objects and statics); each has its own stack and program counter.

**2. What happens to an exception that is not caught in a spawned thread?**
It terminates that thread, printing a stack trace unless a handler is set; other threads continue.

## 2
### Wait: join, do not sleep

You started a worker. How do you know it has finished? The caption: *"`join` waits for completion."* The picture adds `thread (runs)` and `blocked (waiting on I/O)`: `main → thread → blocked`.

### The wrong way: guess with sleep

```java
Thread t = new Thread(() -> result = compute());
t.start();
Thread.sleep(2000);                 // "it should be done by now"
use(result);                         // too early on a slow day; wasted time on a fast one
```

`sleep` waits a *fixed time*, not for the *event*. If the work takes 2.1 seconds on a loaded server, `result` is still unset, and the bug appears only under load. If it takes 10 ms, you wasted 1,990 ms on every call.

### The right way: join

```java
Thread t = new Thread(() -> result = compute());
t.start();
t.join();                            // blocks the caller until t terminates (throws InterruptedException)
use(result);                         // safe: join guarantees the thread's writes are visible
t.join(500);                         // or wait at most 500 ms, then check t.isAlive()
```

`join()` establishes a **happens-before** relationship (next lesson): everything the thread did before finishing is visible to the thread that joined it. That's why reading `result` after `join` is safe without extra synchronisation.

### The thread states while waiting

A thread that is *waiting* is not using a CPU core:

| State | Cause |
|---|---|
| `WAITING` | `join()`, `Object.wait()`, `LockSupport.park()` with no timeout |
| `TIMED_WAITING` | `sleep(ms)`, `join(ms)`, `wait(ms)` |
| `BLOCKED` | waiting to enter a `synchronized` block held by another thread |
| `RUNNABLE` | running or ready to run (also *inside* a blocking I/O call, as the OS sees it) |

The picture's `blocked (waiting on I/O)` box is a thread asleep inside a network or disk call. It occupies a stack and a slot but burns no CPU. Typical request handlers spend 90%+ of their time like this, waiting on a database or another service, which is why having many more threads than cores can make sense for I/O work, and why virtual threads (later) matter so much.

### Join several threads: fan-out and fan-in

```java
List<Thread> workers = new ArrayList<>();
for (int i = 0; i < 4; i++) {
    int shard = i;
    Thread t = new Thread(() -> process(shard), "shard-" + shard);
    workers.add(t);
    t.start();                        // all four start first...
}
for (Thread t : workers) t.join();    // ...then wait for each
// all four are done here
```

Start all before joining any; `start(); join();` inside the same loop would run them one after another. Total time is the slowest worker, not the sum: if the shards take 3, 5, 4 and 6 seconds, the whole job takes about **6 seconds**, not 18.

### Passing results back

A `Runnable` returns nothing. Options for getting a value from a thread:

```java
// 1. Shared holder (correct only because of join): simple, fragile
// 2. Callable + Future via an executor (preferred)
ExecutorService pool = Executors.newFixedThreadPool(4);
Future<Integer> f = pool.submit(() -> compute());      // runs in the pool
int value = f.get();                                    // waits for the result; rethrows failure as ExecutionException
// 3. CompletableFuture (later lesson): compose without blocking
```

`Future.get()` is the executor-world `join` plus the return value, and it carries any exception thrown by the task wrapped in `ExecutionException`, which `join` on a raw thread can't do.

### Waiting patterns beyond join

| Need | Tool |
|---|---|
| Wait for N tasks to finish | `CountDownLatch`: `await()` until the count reaches zero |
| Threads wait for each other at a point | `CyclicBarrier`, `Phaser` |
| One thread waits for a condition | `wait/notify`, `Condition`, or better a `BlockingQueue` |
| Wait for all futures | `CompletableFuture.allOf(...)`, `ExecutorService.invokeAll` |
| Timed wait | Methods with a timeout: `await(5, SECONDS)`, `future.get(2, SECONDS)` |

Always prefer a **timeout** version in server code. An unbounded wait on a hung dependency will hold a thread forever.

### `sleep` has a place, a small one

`Thread.sleep(ms)` is right for: retry back-off delays, polling with an interval, simulations and demos. It is wrong for *synchronisation* (waiting for something to happen). It always throws `InterruptedException`, which brings us to the next step. Note that `sleep` doesn't release any locks you hold.

### Busy-waiting: the other wrong way

```java
while (!done) { }                    // spins at 100% CPU, and `done` may never appear to change (memory model lesson)
while (!done) { Thread.sleep(10); }  // better, still polling and slow to react
```

Use a proper signalling mechanism (`join`, a latch, a blocking queue, a `CompletableFuture`), so the waiting thread is woken exactly when needed and uses no CPU meanwhile.

### Reading the diagram

Three boxes: `main (starts)`, `thread (runs)` and `blocked (waiting on I/O)`. **`main` starts the worker and then it too waits; the worker may itself be blocked on I/O, so both threads can be idle together while only the network is busy.** Say what total time four joined workers of 3, 5, 4 and 6 seconds take, and why.

### What an interviewer will push on

*"How do you wait for a thread to finish?"* "`join()`, which blocks until the thread terminates and also guarantees its writes are visible to me; or, with an executor, `Future.get()` with a timeout, or a `CountDownLatch` for many tasks. I don't use `sleep` to guess."

*"What's wrong with `Thread.sleep` for synchronisation?"* "It waits a fixed time rather than for the event, so it's too short under load, wasteful when fast, and the failure only appears intermittently. A real signal wakes the waiter exactly when the work is done."

> **New words**
> - **`join`:** wait until another thread terminates.
> - **`WAITING` / `TIMED_WAITING` / `BLOCKED`:** thread states while not running.
> - **Fan-out / fan-in:** start many tasks, then collect them.
> - **`Future`:** a handle for a result computed elsewhere.
> - **`CountDownLatch`:** lets threads wait until a count reaches zero.
> - **Busy-waiting:** looping on a condition, wasting CPU.
> - **Happens-before:** a guarantee that one action's effects are visible to another.

### Check yourself

**1. Why is reading `result` safe right after `t.join()`?**
`join` creates a happens-before edge, so all of the thread's writes are visible.

**2. Four workers take 3, 5, 4 and 6 s in parallel. How long until all are joined?**
About 6 seconds (the slowest).

## 3
### Stop: ask, do not kill

The hardest part: ending work early. The caption: *"Interrupt and let the code clean up."* The picture's last box: `join (result)`.

### Why you can't just kill a thread

Early Java had `Thread.stop()`. It was **deprecated in Java 1.2 and removed in newer versions** because it was fundamentally unsafe. Stopping a thread at an arbitrary instruction means:

- It might be halfway through updating a shared structure (a bank balance debited but not credited), leaving it **corrupt**
- It releases every lock it holds at once, exposing half-finished state to other threads
- `finally` blocks and resource cleanup don't run reliably

Imagine pulling the power on a cook mid-recipe: raw dough on the counter, gas on, the knife still in the onion. The better approach is to **ask** the cook to stop and let them finish the current step and tidy up.

### Interruption: the cooperative protocol

Every thread has an **interrupt flag**. `t.interrupt()` doesn't stop anything; it *requests*: it sets the flag, and wakes the thread if it is blocked in `sleep`, `wait`, `join` or an interruptible queue/lock method, by throwing `InterruptedException` inside it.

```java
Runnable worker = () -> {
    try {
        while (!Thread.currentThread().isInterrupted()) {      // check at safe points
            Job job = queue.take();                              // blocking call: throws if interrupted
            process(job);
        }
    } catch (InterruptedException e) {
        // we were asked to stop while waiting; fall through to cleanup
    } finally {
        flushPendingWork();                                     // tidy up: release, close, persist
    }
};
Thread t = new Thread(worker, "job-worker");
t.start();
...
t.interrupt();                                                   // request a stop
t.join(5000);                                                    // wait up to 5 s for it to clean up and exit
if (t.isAlive()) log.warn("worker did not stop in time");
```

The worker decides **when** to look and **how** to wind down. It can finish the current job first, which keeps data consistent.

### The two rules of `InterruptedException`

1. **Never swallow it.** `catch (InterruptedException e) { }` erases the stop request and your thread keeps running while everything above it thinks it's stopping.
2. Either **propagate** it (`throws InterruptedException`), or **restore the flag** and return:

```java
try {
    Thread.sleep(500);
} catch (InterruptedException e) {
    Thread.currentThread().interrupt();       // re-set the flag: callers up the stack can still see it
    return;                                    // and stop what we're doing
}
```

When `InterruptedException` is thrown, the interrupt flag is **cleared**; restoring it is how you pass the message on. Library code you don't control (a method that only returns a value) can't throw it, so it must restore the flag.

`Thread.interrupted()` (static) reads *and clears* the flag; `t.isInterrupted()` only reads it. Prefer the latter in loops.

### Code that doesn't respond

Interruption only works where code **checks** for it or calls an interruptible method. Some things ignore it:

- A tight CPU loop that never checks the flag (`while (true) { x++; }`): add `if (Thread.currentThread().isInterrupted()) return;` at loop boundaries
- Blocking socket reads and `InputStream.read` on classic I/O: close the socket/stream from another thread to unblock it (`SocketException`), or use NIO channels (interruptible) or timeouts (`setSoTimeout`)
- `synchronized` blocks waiting for a monitor: uninterruptible. Use `ReentrantLock.lockInterruptibly()` where responsiveness matters
- Some native or JDBC calls: use statement and network timeouts

### Stop flags: a simple alternative (with a catch)

```java
private volatile boolean running = true;           // must be volatile (next lesson), or the worker may never see the change
public void stop() { running = false; }
public void run() { while (running) { doStep(); } }
```

This works for loops that don't block. A thread sleeping on a queue won't notice `running = false` until it wakes: combine with `interrupt()`. In modern code, prefer the interrupt mechanism and executors' shutdown methods because they cover blocked threads.

### Stopping thread pools

```java
ExecutorService pool = Executors.newFixedThreadPool(4);
...
pool.shutdown();                                       // stop accepting new tasks; finish queued and running ones
if (!pool.awaitTermination(30, TimeUnit.SECONDS)) {   // wait a bounded time
    List<Runnable> dropped = pool.shutdownNow();       // interrupt running workers, return the never-started tasks
    log.warn("{} tasks never started", dropped.size());
    pool.awaitTermination(10, TimeUnit.SECONDS);
}
```

This **graceful shutdown** pattern: stop intake, drain, wait with a deadline, then interrupt as a last resort, belongs in every service's shutdown hook (`Runtime.addShutdownHook`, or Spring's `@PreDestroy`). Kubernetes sends `SIGTERM`, then waits (30 s by default) before `SIGKILL`; your shutdown has to fit in that window.

### Cancelling work with futures

```java
Future<?> f = pool.submit(task);
...
f.cancel(true);              // true = interrupt the running thread; the task must respond to interruption
```

A task that ignores interrupts keeps running even though the future says cancelled. Design tasks to check `isInterrupted()` and to use interruptible calls, with **timeouts on every blocking operation** so nothing waits forever.

### Design rules for stoppable code

1. Every long-running loop checks for cancellation at a **safe point** (between units of work)
2. Blocking calls use **timeouts** or interruptible variants
3. Cleanup is in `finally` / try-with-resources, so it runs when stopped
4. Work is **idempotent or transactional**, so stopping halfway (or crashing) leaves a recoverable state
5. Don't hold locks during long blocking operations
6. Shutdown has a **deadline** and an escalation (interrupt, then log what was lost)
7. Name your threads so the shutdown log tells you who was slow

### Diagnosing hung threads

```
jstack <pid>              # thread dump: each thread, its state and stack, lock owners and deadlock reports
jcmd <pid> Thread.print   # same
kill -3 <pid>             # dump to stdout (Linux/macOS)
```

Look for threads in `WAITING` on the same lock, many threads `BLOCKED` on one monitor, or a worker stuck in a socket read: those lines tell you what to unblock. Take **three dumps a few seconds apart**; a thread in the same place each time is stuck, not just slow.

### The whole answer, in one minute

> "A thread is an independent call stack scheduled by the OS, sharing the heap with every other thread, which is both the power and the danger. I start it with `start()`, never `run()`, and pooling matters because each platform thread costs about a megabyte of stack plus creation and context-switch time. To wait I use `join` or `Future.get` with a timeout, never `sleep` to guess, and `join` also makes the thread's writes visible. I never kill threads, because `stop` is unsafe; I ask them to stop with `interrupt`, which sets a flag and wakes blocking calls with `InterruptedException`; code checks the flag at safe points, never swallows the exception, and either propagates it or restores the flag. Services shut down gracefully: stop intake, drain, wait with a deadline, then `shutdownNow`, and I use thread dumps to find what's stuck."

### Reading the diagram

Four boxes: `main (starts)`, `thread (runs)`, `blocked (waiting on I/O)` and `join (result)`. **The last arrow returns to `main`: either the thread ends normally, or it is asked to stop, cleans up and then ends, and `join` reports that it is done.** Say what is wrong with a `catch (InterruptedException e) {}` block in the worker.

### What an interviewer will push on

*"How do you stop a thread in Java?"* "You can't safely force it; you request cancellation with `interrupt()` and the thread cooperates by checking `isInterrupted()` and handling `InterruptedException`, cleaning up in `finally`. For pools, `shutdown`, `awaitTermination` and finally `shutdownNow`."

*"What should you do when you catch `InterruptedException`?"* "Don't swallow it. Either let it propagate, or restore the flag with `Thread.currentThread().interrupt()` and stop what you're doing, so the cancellation request isn't lost."

> **New words**
> - **Interrupt flag:** a per-thread request to stop.
> - **`InterruptedException`:** thrown when a blocked thread is interrupted.
> - **Cooperative cancellation:** the thread checks and stops itself.
> - **Graceful shutdown:** finishing in-flight work before exiting.
> - **Shutdown hook:** code the JVM runs when exiting.
> - **Thread dump (`jstack`):** a snapshot of every thread's state and stack.
> - **Safe point:** a moment where stopping leaves consistent state.
> - **`SIGTERM` / `SIGKILL`:** polite and forced termination signals.

### Check yourself

**1. Why was `Thread.stop()` removed?**
Killing a thread at an arbitrary point can leave shared data half-updated and release locks with inconsistent state.

**2. What does `t.interrupt()` do to a thread blocked in `sleep`?**
It makes `sleep` throw `InterruptedException`, waking the thread.
