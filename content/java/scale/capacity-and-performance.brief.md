### What this is about
"How many instances do we need?" has a method: peak load, what one instance handles, spare headroom, and surviving the loss of a whole availability **zone**.

### What you need to know
- Needed instances `= ceil(peak / (per instance × utilisation))`.
- After losing one of `zones`, the other `zones − 1` must hold all of them.
- **Little's law**: in flight = rate × time.
- A pool can deadlock if every thread holds one connection and waits for another.

### What you'll do
Run the first cell, then do the task.

## Task 1
In `Capacity`:
- `instances(peakRps, perInstanceRps, utilisation, zones)`: the fewest, spread evenly over the zones, that still serve the peak with one zone lost. Fewer than 2 zones throws `IllegalArgumentException`.
- `minimumPool(threads, perThread)`: `threads × (perThread − 1) + 1`.
