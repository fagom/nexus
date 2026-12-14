## 1
Throw as soon as something is wrong, with a message that names the values: `"order 42 has no lines"` beats `"invalid"`. The stack trace records where it happened, so a failure caught three layers later still points to the real line. Returning `null` or -1 instead hides the problem until it surfaces somewhere unrelated.

## 2
A `SQLException` means little to the code that places orders. Wrap it: `throw new OrderStoreException("saving order 42", e)`. Passing `e` as the cause keeps the original trace under “Caused by”. Dropping it is the most expensive mistake in this area, because the logs then show where you noticed, not what broke.

## 3
Let exceptions travel up to a boundary, such as a web handler, which logs once with the full trace and maps them to a status code. Logging and rethrowing at each layer prints the same failure four times. Never catch and ignore. Use try-with-resources so files and connections close on every path.
