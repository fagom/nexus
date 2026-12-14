## Going deeper

`ThreadPoolExecutor` starts threads up to the core size, then queues, and only when the queue is full grows towards the maximum, so a large or unbounded queue means the maximum is never used. Scheduled executors stop repeating a task that throws, silently. `ForkJoinPool` steals work and suits divide-and-conquer computation; blocking in it needs care. Propagate request context to pool threads explicitly.

## Harder questions, answered

**Why did the nightly task stop running?** An uncaught exception cancelled the schedule; catch and log inside the task.

**What queue size would you pick?** The number of tasks that can be completed within the caller's patience, derived from service time and pool size, then confirmed by load test.

## A worked example

```java
var pool = new ThreadPoolExecutor(
        16, 16, 0, TimeUnit.SECONDS,
        new ArrayBlockingQueue<>(100),
        new ThreadPoolExecutor.AbortPolicy());

try {
    pool.execute(() -> handle(request));
} catch (RejectedExecutionException e) {
    respond(503, "busy, retry later");
}
```

Sizing starts from Little's law: threads needed = arrival rate × time each takes. At 200 requests per second and 50 ms each, about 10 are busy on average, so 16 leaves headroom. With a queue of 100 and that service rate, the longest wait is around 300 ms. Choose the queue length from the wait you can accept.

For CPU-bound work, use about one thread per core; more only adds context switching. For blocking I/O, many more threads, or virtual threads with a semaphore.

## Common mistakes

- `newFixedThreadPool` with its unbounded queue, or `newCachedThreadPool` with unbounded threads.
- Expecting a pool to grow past its core size while the queue still has room. It does not.
- One shared pool for fast and slow work, so the slow work starves everything.
- A task that waits for another task in the same pool, which deadlocks when all threads are waiting.
- Never shutting the pool down, which keeps the JVM alive.

## What interviewers probe

You may be asked to describe what happens when a task is submitted: run on a new core thread, else queue, else add a thread up to the maximum, else reject. Then how to shut down: `shutdown` stops intake and finishes queued work, `shutdownNow` interrupts. Mention metrics: active threads, queue depth, rejections and time spent waiting. Waiting time is the earliest sign of overload.

## Check yourself

**Why give each dependency its own pool or semaphore?** So that one slow service can only exhaust its own share. This is the bulkhead pattern, and it turns a full outage into a partial one.

## Practice

Create a pool with two threads and a queue of two, submit ten tasks that sleep, and watch which are rejected. Change the policy to caller-runs and see the submitting thread slow down. Then submit a task that throws, once with `execute` and once with `submit`, and notice that only one prints anything.

Write a clean shutdown: `shutdown`, `awaitTermination` with a limit, then `shutdownNow`, restoring the interrupt flag if you are interrupted while waiting. Those few lines are often asked for and often wrong.

## In one minute

A pool has threads, a queue and a rule for rejection. Size the threads from the work, bound the queue from the wait you can accept, reject early when full, separate pools by dependency and shut down cleanly. Watch queue time, which rises before anything else does.

## One more question

**What happens to queued tasks at shutdown?** `shutdown` runs them; `shutdownNow` returns them unrun, so decide what to do with that list.
