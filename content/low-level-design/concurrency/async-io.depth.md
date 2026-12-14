## Decisions and trade-offs

- **Async or threads:** very many waiting operations favour async; simple code and blocking libraries favour threads.
- **Concurrency limit** per downstream.

## How it fails

A blocking call freezes every task, unawaited tasks lose errors, unlimited gathering overwhelms a service and cancellation is swallowed.

## In production

Watch event loop delay, set timeouts, bound concurrency, keep references to background tasks and move CPU work elsewhere.
