## 1
A container limit of 2 GB covers heap, metaspace, thread stacks, code cache and direct buffers. Giving `-Xmx2g` guarantees trouble: the kernel kills the process with exit code 137 and no Java exception or heap dump. Start with `-XX:MaxRAMPercentage=70` and measure the rest.

## 2
On shutdown the orchestrator sends SIGTERM and waits, often 30 seconds, before SIGKILL. A shutdown hook, or the framework's graceful shutdown, should fail readiness, stop taking new work, finish requests in progress and close pools. Make sure Java is process 1 or receives the signal.

## 3
Liveness asks whether the process should be restarted; readiness asks whether it should receive traffic. A service warming its caches is alive but not ready. Putting a database check in liveness makes every instance restart when the database is slow, turning a slowdown into an outage.
