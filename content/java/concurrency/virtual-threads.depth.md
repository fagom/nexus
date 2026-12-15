## Going deeper

Virtual threads are daemon threads with priority fixed, and creating a million is feasible because their stacks live on the heap and grow as needed. Deep stacks still cost memory, and more live tasks mean more live objects for the collector. Libraries that block in native code hold the carrier. CPU-bound tasks do not yield voluntarily at any time slice, so a few can monopolise the carriers. Observe pinning with the JDK's flight recorder events.

## Harder questions, answered

**Do you still need reactive programming?** Less often. It remains useful for streaming with backpressure; for request and response, blocking code on virtual threads is simpler.

**What limits throughput after switching?** Usually the database pool or a downstream rate limit, which were previously hidden behind the thread pool size.

## A worked example

```java
var limit = new Semaphore(20);

try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
    for (String id : ids) {
        executor.submit(() -> {
            limit.acquire();
            try { save(client.fetch(id)); }
            finally { limit.release(); }
            return null;
        });
    }
}
```

Ten thousand IDs create ten thousand cheap threads, but only 20 talk to the service at once. Leaving the try block waits for them all. If each fetch takes 100 ms, throughput is about 200 per second, set by the permit count and not by any pool. Raise the number only if the service can take it.

## Common mistakes

- Pooling virtual threads, which brings back the limit they removed.
- Expecting faster CPU work.
- Caching expensive objects in `ThreadLocal`, which now means one copy per task.
- Forgetting limits on downstream calls.
- Long blocking inside a native call, which pins the carrier. On older releases `synchronized` around I/O did the same; Java 24 largely removed that.

## What interviewers probe

The central question is what changes and what does not. Changes: a thread per task is cheap, so blocking code is fine for I/O concurrency. Unchanged: locks, races, memory visibility, connection limits and CPU capacity. Compare with reactive libraries, which reach similar scale with callbacks, at the cost of readability and stack traces. You might be asked how you would migrate a service: switch the request executor, then watch for pool exhaustion, memory growth and pinning events in Flight Recorder before going further.

## Check yourself

**Would virtual threads help a service that spends 95% of its time computing?** No. The work is limited by cores. They help when threads mostly wait.

**What protects the database now?** The connection pool's size and wait timeout, plus an explicit limit on in-flight requests, so overload is rejected early rather than piling up as waiting threads.

## Practice

Run ten thousand tasks that sleep 100 ms, first on a fixed pool of 200 platform threads and then with one virtual thread per task. The first takes about five seconds and the second a little over 100 ms. Repeat with a task that computes instead of sleeping, and the difference disappears. Those two experiments explain the feature better than any description.

Then add a semaphore of 50 and predict the new time before running it: about twenty seconds, since 10,000 tasks of 100 ms pass through 50 at a time.

## In one minute

Cheap threads for waiting work: one per task, never pooled, with explicit limits on whatever is scarce. They add no CPU.
