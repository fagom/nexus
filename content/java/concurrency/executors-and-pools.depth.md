## Going deeper

`ThreadPoolExecutor` starts threads up to the core size, then queues, and only when the queue is full grows towards the maximum, so a large or unbounded queue means the maximum is never used. Scheduled executors stop repeating a task that throws, silently. `ForkJoinPool` steals work and suits divide-and-conquer computation; blocking in it needs care. Propagate request context to pool threads explicitly.

## Harder questions, answered

**Why did the nightly task stop running?** An uncaught exception cancelled the schedule; catch and log inside the task.

**What queue size would you pick?** The number of tasks that can be completed within the caller's patience, derived from service time and pool size, then confirmed by load test.
