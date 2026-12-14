## 1
`@log_calls` above `def pay` means `pay = log_calls(pay)`. The wrapper receives `*args, **kwargs`, does something, calls the original and returns its result. Forgetting that `return` makes every decorated function return `None`. `functools.wraps` keeps the original name and docstring.

## 2
There are three layers: `retry(times)` returns a decorator, which takes the function and returns the wrapper. Each call of the wrapper then tries up to three times. Retry only errors that may pass, and only operations that are safe to repeat.

## 3
`with timer("load"):` runs setup, then the block, then teardown. `@contextlib.contextmanager` turns a generator with one `yield` into such an object. Put the cleanup in `finally` around the `yield`, or an exception in the block will skip it.
