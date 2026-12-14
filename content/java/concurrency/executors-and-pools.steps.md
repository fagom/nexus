## 1
`executor.submit(task)` returns a `Future` at once, and a pool thread runs the task later. Separating what to run from how to run it lets you change the number of threads in one place. An exception thrown inside `submit` is stored in the future and stays invisible unless someone calls `get`.

## 2
With 10 threads taking 100 ms per task, throughput is 100 per second. At 150 arrivals per second the queue grows by 50 every second. `Executors.newFixedThreadPool` uses an unbounded queue, so it grows until memory runs out. Build a `ThreadPoolExecutor` with a queue of fixed capacity.

## 3
When the queue is full, `AbortPolicy` throws and you return 503, while `CallerRunsPolicy` makes the submitter do the work, slowing the source down. A request that has waited longer than the client's timeout is wasted work, so also drop expired tasks instead of executing them.
