### What this is about
`count++` is three steps: read, add, write. Two threads interleave and updates vanish. `volatile` makes writes visible but does not fix this.

### What you need to know
- **Atomic**: happens as one step.
- `ConcurrentHashMap.merge(key, 1L, Long::sum)` updates atomically.
- "Check then create" lets two threads both create.
- The **holder idiom**: a nested class's static field is created once, safely, on first use.

### What you'll do
Run the first cell and see both counts come up short. Then do the task.

## Task 1
Make `Metrics` thread-safe:
- `increment(name)` and `get(name)` never lose an update
- `Metrics.instance()` creates exactly one object, even with 16 threads asking at once

Keep the `created++` in the constructor: the check reads it.
