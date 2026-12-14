## Going deeper

A JVM picks defaults from the limits it detects, so check them with `-XshowSettings:system` inside the container. Each thread reserves a stack, so thousands of threads consume memory outside the heap. Run the process so it receives signals directly: a shell wrapper that does not forward `SIGTERM` means a hard kill after the grace period. Start-up, liveness and readiness probes answer different questions and need different thresholds.

## Harder questions, answered

**How would you set memory for a 2 GB container?** Start with about 70% heap, measure non-heap use under load and adjust; keep a margin, since the kernel gives no warning.

**Why are requests dropped during deploys despite graceful shutdown?** The load balancer still sends traffic briefly after `SIGTERM`; keep accepting for a few seconds after marking not ready.
