### What this is about
Functions can remember things and wrap other functions. That is what closures and decorators are, and they are behind much library code you use.

### What you need to know
- Arguments after `*` must be passed by name; `*args` and `**kwargs` collect extras.
- A **closure** is an inner function that keeps the variables around it.
- A **decorator** takes a function and returns a replacement.
- `functools.wraps(fn)` keeps the original name.

### What you'll do
Run the first cells, including why `late` gives `[2, 2, 2]`. Then do both tasks.

## Task 1
Write `make_averager()`, returning a function `add(value)` that returns the average of every value given to **that** averager so far.

**Example:** 10, 20, 30 give 10, 15, 20.

## Task 2
Write `retry(attempts, on)`, used as `@retry(3, (ConnectionError,))`.
- Call the function up to `attempts` times while it raises one of the types in `on`.
- After the last failure, let that error reach the caller.
- Other errors are not retried.
- The wrapped function keeps its name.
