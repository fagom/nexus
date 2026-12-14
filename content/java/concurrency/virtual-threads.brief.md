### What this is about
**Virtual threads** are so cheap you can have one per waiting task. What still needs limiting is the thing being called: a database or API cannot take thousands of requests at once.

### What you need to know
- `Executors.newVirtualThreadPerTaskExecutor()` in try-with-resources waits for its tasks.
- Don't pool virtual threads; limit with a `Semaphore`.
- `acquire()` before the call, `release()` in `finally`.
- Collecting futures in order keeps results in order; `get()` rethrows failures.

### What you'll do
Run the first cell: 10,000 sleeping tasks finish almost together. Then do the task.

## Task 1
Write `static List<String> all(List<Integer> ids, Function<Integer, String> fetch, int limit) throws Exception` in `Fetcher`.
- Fetch every id concurrently, at most `limit` at once.
- Return results in the order of `ids`.
- If any call throws, the method throws.
