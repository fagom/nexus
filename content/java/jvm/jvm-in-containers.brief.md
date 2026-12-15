### What this is about
When a container is replaced it should stop accepting work, finish what it has and then exit. Otherwise every deployment drops requests.

### What you need to know
- The JVM sizes itself from the container's CPU and memory limits.
- On `SIGTERM`, shutdown hooks run.
- A **readiness** check tells the load balancer to stop sending traffic.
- `synchronized` methods with `wait` and `notifyAll` let one thread wait for others.

### What you'll do
Run the first cell to see what the JVM detects. Then do the task.

## Task 1
Write `Gate`, safe across threads:
- `boolean enter()`: counts a request in; false once draining
- `void leave()`: counts it out
- `boolean ready()`: false once draining
- `boolean drain(long millis)`: start draining and wait for all requests to leave; true as soon as none remain, false on timeout
