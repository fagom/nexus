### What this is about
A **decorator** adds behaviour around a function without editing it: logging, timing, retrying. You write two that services rely on.

### What you need to know
- `@retry(3)` means `flaky = retry(3)(flaky)`: three nested functions.
- `functools.wraps` keeps the name and docstring.
- `nonlocal` lets an inner function change an outer variable.
- A **circuit breaker** stops calling something that keeps failing.

### What you'll do
Run the first cells for a logging decorator and a timer. Then do both tasks.

## Task 1
Write `retry(times)`: call the function up to `times` times until it does not raise, and return its result. If all attempts fail, raise the last error. Keep the function's name.

## Task 2
Write `breaker(limit)`:
- Count failures in a row; a success resets the count. The error itself still reaches the caller.
- After `limit` of them, raise `RuntimeError("open")` **without calling** the function.
- Each decorated function has its own count.
