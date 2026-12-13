## The loop

One thread switches between coroutines at each `await`. A blocking call inside a coroutine stops all of them; move it to `asyncio.to_thread`.

## Failures

`gather(..., return_exceptions=True)` collects errors instead of losing the other results. `TaskGroup` cancels siblings when one fails.
