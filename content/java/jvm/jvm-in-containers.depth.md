## Going deeper

A JVM picks defaults from the limits it detects, so check them with `-XshowSettings:system` inside the container. Each thread reserves a stack, so thousands of threads consume memory outside the heap. Run the process so it receives signals directly: a shell wrapper that does not forward `SIGTERM` means a hard kill after the grace period. Start-up, liveness and readiness probes answer different questions and need different thresholds.

## Harder questions, answered

**How would you set memory for a 2 GB container?** Start with about 70% heap, measure non-heap use under load and adjust; keep a margin, since the kernel gives no warning.

**Why are requests dropped during deploys despite graceful shutdown?** The load balancer still sends traffic briefly after `SIGTERM`; keep accepting for a few seconds after marking not ready.

## A worked example

A 2 GB container running a web service with 200 platform threads:

| Part | Approximate |
|---|---|
| Heap (`MaxRAMPercentage=70`) | 1.4 GB |
| Metaspace and class data | 150 MB |
| Thread stacks in actual use | 100 MB |
| Code cache | 100 MB |
| Direct buffers and native | 100 MB |

That leaves only about 150 MB spare. Run with `-XX:NativeMemoryTracking=summary` and `jcmd <pid> VM.native_memory` to see real figures, and load test before trusting the table.

```
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=70", "-jar", "/app.jar"]
```

The exec form makes Java process 1, so it receives SIGTERM. The shell form would run a shell first, which may not pass the signal on.

## Common mistakes

- `-Xmx` equal to the container limit.
- A CPU limit of less than one core, which makes the JVM choose the serial collector and tiny pools, and throttles during start-up.
- Writing logs to files inside the container.
- No readiness check, so traffic arrives before the service can answer.
- Running as root.

## What interviewers probe

Expect: why was the pod killed with no Java error? Exit 137 means the kernel's limit was exceeded by total memory, not heap; an `OutOfMemoryError` would have been a Java-level message. Know how the JVM reads container limits (it does so automatically on modern versions) and how `availableProcessors` affects pool sizes. For shutdown, walk through the sequence and add that the load balancer may still send requests for a few seconds after SIGTERM, so a short delay before closing the listener avoids errors.

## Check yourself

**Why are CPU limits painful for Java?** Start-up and JIT compilation need bursts of CPU, and throttling stretches them, delaying readiness and causing timeouts. Many teams set a generous request and test carefully before setting a tight limit.

## Practice

Run a container with a 512 MB limit and print `Runtime.getRuntime().maxMemory()` and `availableProcessors()`, with and without `MaxRAMPercentage`. The default heap is only a quarter of the limit, which surprises many teams. Then allocate direct buffers until the container is killed, and check the exit code.

Finally send `docker stop` to a program with a shutdown hook, started once in exec form and once through a shell, and see which one gets to run the hook.

## In one minute

The limit covers the whole process, so size the heap as a fraction, leave room for the rest, give start-up enough CPU, handle SIGTERM and keep readiness and liveness separate. Exit code 137 points to memory outside what Java reports.

Measure before tuning.
