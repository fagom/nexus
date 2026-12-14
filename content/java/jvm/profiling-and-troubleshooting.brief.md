### What this is about
When a service hangs, a **thread dump** shows where every thread is. Hundreds of lines become clear once grouped by what they wait for.

### What you need to know
- States: `RUNNABLE` (working), `BLOCKED` (on a lock), `WAITING` or `TIMED_WAITING`.
- Many threads at the same top frame point at a bottleneck.
- A pool is **saturated** when nearly all its threads are waiting.
- `Collectors.groupingBy` with `counting()`.

### What you'll do
Run the first cell to see a thread waiting for a lock. Then do the task.

## Task 1
In class `Triage`:
- `summarise(samples)`: for threads that are not `RUNNABLE`, group by state and top frame; lines `"<count> <state> <topFrame>"`, largest first, ties by frame.
- `saturated(samples, prefix)`: true if at least 90% of threads whose names start with `prefix` are not `RUNNABLE`; false if none match.
