## How they work

Virtual threads (Java 21) are scheduled by the JVM onto a small set of carrier platform threads. When one blocks in the JDK's I/O or locks, its stack moves to the heap and the carrier picks up another. You keep the simple thread-per-request style and straightforward stack traces.

`Executors.newVirtualThreadPerTaskExecutor()` creates one per task. In Spring Boot, `spring.threads.virtual.enabled=true` uses them for request handling.

## What changes

A thread pool used to limit concurrency by accident. Now nothing does, so a surge reaches your database. Limit with a `Semaphore` around the scarce resource, and keep admission control at the edge.

Thread-local caches that assumed a few hundred threads now multiply by hundreds of thousands.

## Decisions and trade-offs

- Good for I/O-bound services with much waiting. Little use for compute.
- Simpler than reactive code for most services; reactive still has a case for streaming with backpressure.

## How it fails

- In Java 21 to 23, blocking inside `synchronized` pins the carrier; enough pinned threads and the application stalls. JEP 491, in JDK 24, addresses this.
- Unlimited concurrency exhausts connection pools and floods dependencies.
- Old thread dump tools show a flat or partial view; use `jcmd Thread.dump_to_file`.

## In production

Roll out per service and watch latency, carrier utilisation and downstream errors. A 2023 talk on Java at Netflix (Further reading) planned to replace thread pools with virtual threads, while warning that adding them to CPU-heavy work can reduce performance: "not a free lunch".
