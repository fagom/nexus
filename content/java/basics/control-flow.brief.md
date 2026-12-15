### What this is about
A `switch` can be an **expression** that yields a value, and the compiler checks that every case is covered. You use clear conditions to decide whether a failed request is worth retrying.

### What you need to know
- `case SAT, SUN -> "weekend";` has no fall-through.
- Over an enum, a switch expression must handle every value.
- HTTP: 2xx success, 429 too many requests, 5xx server error.
- Retrying only helps failures that may be temporary.

### What you'll do
Run the first cell, then do the task.

## Task 1
Write `static String decide(int status, int attempt)` in class `Retry`, returning:
- `"ok"` for any 2xx status
- `"retry"` for 429 or 5xx **except 501**, while `attempt` is below 3
- `"fail"` otherwise
