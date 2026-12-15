## Going deeper

A thread moves between new, runnable, blocked (waiting for a monitor), waiting, timed waiting and terminated. A Java "runnable" thread may in fact be waiting inside a native I/O call, so a dump needs the stack as well as the state. Daemon threads do not keep the JVM alive and are stopped without running `finally` blocks at exit. `Thread.stop` is unsupported because it released locks with invariants half updated, which is why cancellation is cooperative. Blocking classic socket reads do not respond to interrupt on platform threads; closing the socket or a read timeout does.

## Harder questions, answered

**How would you stop a thread stuck in a library that ignores interrupts?** Close the resource it waits on, use the library's timeout, or isolate it in a process you can kill.

**Why is `ThreadLocal` risky with pools?** The value outlives the task, leaking data into the next request and keeping objects alive. Remove it in `finally`, or use scoped values where your Java version has them.

## A worked example

```java
Thread worker = Thread.ofPlatform().name("indexer").start(() -> {
    try {
        while (!Thread.currentThread().isInterrupted()) {
            Job job = queue.take();
            index(job);
        }
    } catch (InterruptedException e) {
        Thread.currentThread().interrupt();
    } finally {
        closeIndex();
    }
});

worker.interrupt();
worker.join(5_000);
```

The loop checks the flag between jobs, and `take` throws if interrupted while waiting. The index is closed on every path. `join` has a limit so a stuck worker cannot block shutdown for ever. Naming the thread makes thread dumps readable.

## Common mistakes

- Calling `run` instead of `start`, which executes on the current thread.
- Creating a thread per request without any limit.
- Sharing a mutable object with no synchronisation.
- Assuming an uncaught exception stops the program. It ends only that thread, sometimes silently.
- Using `Thread.stop`, which is removed because it could leave data half-updated.
- `ThreadLocal` values left in pooled threads, leaking one request's data into the next.

## What interviewers probe

Expect process against thread, the states a thread moves through (new, runnable, blocked, waiting, timed waiting, terminated) and what `wait`, `sleep` and `join` each do with locks: `wait` releases the monitor, `sleep` does not. You may be asked how many threads to create; answer from the nature of the work, cores for computation, waiting ratio for I/O. Say that in application code you rarely create threads directly, but use an executor, so the number is controlled in one place and exceptions can be handled.

## Check yourself

**What is a daemon thread?** One that does not keep the JVM alive. When only daemons remain the process exits, without running their `finally` blocks, so never give them work that must complete.

**What does a context switch cost?** Some microseconds directly, more through cold caches. With thousands of runnable threads that overhead becomes visible.

## Practice

Start a worker that reads from a queue, then stop it two ways: by interrupting it, and by putting a special stop item on the queue. Compare them. Interruption stops it promptly; the marker lets it finish what was queued first.

Then write code that swallows `InterruptedException` in a loop and watch shutdown hang. It is the clearest demonstration of why the flag must be restored. Add an uncaught exception handler to a thread factory so that failures are logged with the thread's name.

## In one minute

Threads share the heap and have their own stacks. Platform threads are costly, so bound them. Stop them by interruption, never swallow it, and join rather than sleep. In application code, hand tasks to an executor instead of creating threads yourself.
