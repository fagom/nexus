### What this is about
Diagnosing memory trouble starts with the GC log: how long the pauses are, and whether memory left after collection keeps climbing.

### What you need to know
- A healthy heap goes up and down like a **sawtooth**.
- If the level **after** collection only rises, something is being kept.
- **p99** by nearest rank: sort, take position `ceil(0.99 × n)` counting from 1.
- Different collectors trade pause length for throughput.

### What you'll do
Run the first cell to see which collector is in use. Then do the task.

## Task 1
Write `static Report of(List<String> lines)` in `GcReport`. Each line is `"<pauseMillis> <heapAfterMB>"`.

**Return** `Report(p99PauseMillis, maxPauseMillis, leakSuspected)`. A leak is suspected only if there are at least 5 samples, the heap never decreases, and the last value is at least 1.5 times the first.
