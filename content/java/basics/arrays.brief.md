### What this is about
An array is a fixed block of memory, and walking it in order is fast. A **ring buffer** reuses one array to hold the latest values, as logs and metrics do.

### What you need to know
- An array's length never changes.
- Reading neighbouring elements is faster than jumping (**locality**).
- `index % capacity` wraps around to the start.
- Returning your internal array lets a caller change it: return a copy.

### What you'll do
Run the first cell and compare the two loop orders. Then do the task.

## Task 1
Write class `Recent` with:
- a constructor `Recent(int capacity)`, throwing `IllegalArgumentException` below 1
- `void add(int value)`, overwriting the oldest once full
- `int[] values()`, the values held, **oldest first**, as a new array

**Example:** capacity 3 after adding 1 to 5 gives `[3, 4, 5]`.
