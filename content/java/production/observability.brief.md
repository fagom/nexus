### What this is about
Metrics tell you how often and how slow. Tags let you break them down, but a tag with a user id in it creates millions of series and overloads the metrics system.

### What you need to know
- A **timer** records count and duration.
- `registry.timer(name, "tag", value, ...)`.
- **Cardinality**: the number of different tag values; keep it small.
- Record in `finally` so failures are measured too.

### What you'll do
Run the first cell to see a tagged counter. Then do the task.

## Task 1
Write `static <T> T call(MeterRegistry registry, String route, Supplier<T> action)` in `Instrumented`.
- Run `action` and return its result, rethrowing any failure.
- Record the timer `http.server.requests` with tags `route` and `outcome` (`ok` or `error`).
- In `route`, replace all-digit segments with `{id}`: `/users/7` becomes `/users/{id}`.
