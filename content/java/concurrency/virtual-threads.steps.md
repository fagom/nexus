## 1
A virtual thread is managed by the JVM, and its stack lives on the heap, starting small. A million of them is feasible. So create one per request with `Executors.newVirtualThreadPerTaskExecutor()` and do not pool them: a pool exists to reuse something expensive, and these are not.

## 2
When code calls a blocking read, the JVM parks the virtual thread and frees its carrier, one of roughly as many platform threads as cores. Plain sequential code scales like callback code. CPU-bound work gains nothing, since the number of cores is unchanged, and very long computations can hog carriers.

## 3
Ten thousand threads can now ask for a database connection from a pool of 20. Limit concurrency explicitly, `semaphore.acquire()` before the call and `release()` in `finally`, or rely on the pool's own wait timeout. The old thread pool was limiting load by accident, and that limit disappears.
