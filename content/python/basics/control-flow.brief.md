### What this is about
Loops, unpacking and `match` are how Python code makes decisions. You use pattern matching on events, then write the retry loop every networked program needs.

### What you need to know
- `for a, b in zip(...)` and `enumerate(..., start=1)` unpack as you loop.
- A loop's `else` runs only if it was not stopped by `break`.
- `match` can check a dictionary's shape: `case {"type": "key", "key": k}:`.
- **Exponential backoff**: wait 1, 2, 4... seconds, with a cap.

### What you'll do
Run the first cells, then do both tasks.

## Task 1
Write `describe(event)` using `match`:
- `{"type": "click", "x": 1, "y": 2}` gives `"click at 1,2"`
- `{"type": "key", "key": "q"}` gives `"key q"`
- anything else gives `"unknown"`

## Task 2
Write `poll(fetch, timeout, clock, sleep)`. `clock()` gives the current time and `sleep(s)` waits, passed in so tests need not really wait.
- Call `fetch()` until it returns something other than `None` (0 counts).
- Wait 1, 2, 4, 8, 8... seconds, never past the deadline.
- When time is up raise `TimeoutError`.

**Example:** with a timeout of 20 the waits are 1, 2, 4, 8, 5.
