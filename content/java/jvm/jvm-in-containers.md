## Memory

The JVM reads the cgroup limit. `-XX:MaxRAMPercentage=70` leaves room for metaspace, thread stacks, code cache, direct buffers and libraries. The default percentage is much lower, which wastes memory in containers.

## CPU

`availableProcessors` reflects the limit and sizes GC threads, the common pool and many libraries. Very low limits cause throttling: the process is paused for the rest of the period, which looks like random latency.

## Start and stop

Liveness says "restart me if this fails"; readiness says "send me traffic". On `SIGTERM`, mark not ready, wait for the load balancer to notice, finish requests, close pools. Spring Boot has graceful shutdown built in.

## Decisions and trade-offs

- A few large instances share caches and waste less memory; many small ones isolate failures better.
- CPU limits give predictability and cost throttling; many teams set requests and leave limits generous.

## How it fails

- A liveness check that calls the database restarts every instance when the database blips.
- A health check that only says the process is up keeps routing traffic to a server that returns errors; Amazon's article on health checks (Further reading) describes exactly such a case.
- Shutdown that ignores in-flight work loses or duplicates it on every deploy.

## In production

Alert on restarts and on memory close to the limit. Test a rolling deploy under load and count failed requests; it should be zero.
