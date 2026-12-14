## Executors

`ExecutorService` runs tasks and returns futures. `ThreadPoolExecutor(core, max, keepAlive, unit, queue, factory, handler)` exposes every choice. Note that extra threads beyond `core` start only when the queue is full.

`shutdown()` stops new work and finishes queued tasks; `shutdownNow()` interrupts. Since Java 19 an executor is `AutoCloseable`.

## Sizing

For waiting-heavy work a common estimate is cores × (1 + wait ÷ compute). Then measure. The real limit is often downstream, such as a connection pool.

## Decisions and trade-offs

- **One shared pool or several?** Separate pools per dependency stop one slow call from consuming every thread (bulkheads), at the cost of idle threads.
- **Queue length:** about what you can clear within the caller's timeout.

## How it fails

- Tasks waiting on other tasks in the same pool deadlock it.
- Exceptions from `submit` are never read, so failures vanish.
- Work queued longer than the client's timeout is done for nobody.

Amazon's article on load shedding (Further reading) describes this loop: clients time out and retry, so an overloaded server spends its capacity on requests nobody is waiting for. Shedding excess load early keeps the accepted requests fast.

## In production

Export active threads, queue depth, queue wait and rejections. Queue wait is the earliest sign of trouble. Give each pool a name, and set limits from load tests rather than defaults.
