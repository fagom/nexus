### What this is about
An unbounded queue hides overload until memory runs out. A **bounded** pool says no quickly, which lets callers back off. This is load shedding.

### What you need to know
- `ThreadPoolExecutor(core, max, keepAlive, unit, queue)`.
- With an `ArrayBlockingQueue`, a full pool throws `RejectedExecutionException`.
- `Executors.newFixedThreadPool` has an **unbounded** queue.
- `close()` waits for accepted tasks; `shutdownNow()` abandons them.

### What you'll do
Run the first cell: 4 accepted, 6 rejected. Then do the task.

## Task 1
Write `Server(int threads, int queue)` with:
- `boolean offer(Runnable task)`: false, without blocking, when all threads are busy and the queue is full, or after close
- `void close()`: return only after every accepted task has run

**Example:** 2 threads and a queue of 3 accept 5 blocked tasks.
