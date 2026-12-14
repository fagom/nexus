## 1
Calling `fetch()` creates a coroutine object and runs nothing until it is awaited. While one coroutine waits for the network, the event loop runs others on the same thread. Forgetting `await` gives a warning that it was never awaited, and the work silently does not happen.

## 2
`await asyncio.gather(a(), b(), c())` or a `TaskGroup` starts all three, so the total is about one second instead of three. Awaiting them one by one in a loop is sequential. A blocking call such as `time.sleep` freezes every task; use `asyncio.sleep` or `to_thread`.

## 3
`async with sem:` with a value of 10 allows ten requests at a time however many tasks exist. `async with asyncio.timeout(5):` cancels what is inside after five seconds. Without limits, a thousand tasks hit a service at once and most of them fail together.
