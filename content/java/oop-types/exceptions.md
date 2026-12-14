## The hierarchy

`Throwable` splits into `Error` (the JVM is in trouble; do not catch) and `Exception`. `RuntimeException` and its subclasses are unchecked; other exceptions are checked and must be caught or declared.

`finally` runs however the block exits. For anything `AutoCloseable`, use `try (var in = ...)`, which closes automatically and keeps the original exception.

## Writing good ones

State what was being attempted, with identifiers: `"charge failed for order 812"`. Preserve the cause. Define your own type when callers need to react differently to it.

## Decisions and trade-offs

- **Retryable or not?** Make it visible in the type, so retry logic does not guess from messages.
- **Exceptions for control flow** are slow to create (the stack is captured) and obscure the logic. Use a return value for expected outcomes on hot paths.
- **What to expose:** callers get a stable error code; internal details stay in logs.

## How it fails

- `catch (Exception e) {}` hides the failure until something else breaks far away.
- Logging and rethrowing at every layer prints one failure five times.
- Catching `InterruptedException` and ignoring it makes shutdown hang; restore the flag with `Thread.currentThread().interrupt()`.
- Forgetting to close connections exhausts the pool, and the service stops under load while CPU looks idle.

## In production

Handle errors centrally (a filter or `@ControllerAdvice`) and return a consistent body with a correlation id. Alert on error rates, not single exceptions. Never put stack traces or SQL in responses. Treat timeouts as "outcome unknown", not "failed": the other side may have done the work.
