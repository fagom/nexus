### What this is about
Calling a dependency that is down wastes time and threads. A **circuit breaker** notices, fails fast for a while, then tries once to see whether it has recovered.

### What you need to know
- States: **closed** (calls pass), **open** (fail at once), **half-open** (one trial).
- Count **consecutive** failures; a success resets.
- Keep the state inside `synchronized` blocks, but don't hold the lock while calling.
- The clock is passed in, so tests control time.

### What you'll do
Run the first cell to see a bulkhead shed requests. Then do the task.

## Task 1
Complete `Breaker(threshold, openMillis, clock)` with `call(action)`.
- After `threshold` failures in a row it opens; open calls throw `Open` without running the action.
- After `openMillis`, exactly **one** trial runs.
- Trial success closes it; trial failure reopens it for another `openMillis`.
