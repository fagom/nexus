### What this is about
A lambda is a function you can pass around and run later. A **lazy** supplier delays expensive work until needed and does it once, even with many threads asking.

### What you need to know
- `Supplier<T>` has one method, `T get()`.
- `andThen` and `compose` chain functions in opposite orders.
- A `synchronized` method lets one thread in at a time.
- Use a separate boolean for "done": the value itself may be `null`.

### What you'll do
Run the first cell, then do the task.

## Task 1
Write `static <T> Supplier<T> of(Supplier<T> source)` in `Lazy`. The returned supplier:
- calls `source` only when first asked
- calls it at most once after it succeeds, caching even `null`
- caches nothing if it throws, so the next call tries again
- is safe to use from many threads
