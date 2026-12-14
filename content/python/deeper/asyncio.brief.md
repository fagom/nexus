### What this is about
While one request waits for the network, others can run. `asyncio` does this in one thread. The skill is limiting how many run at once and surviving slow or failing ones.

### What you need to know
- `async def` makes a coroutine; `await` pauses it until a result arrives.
- `asyncio.gather` runs many together and returns results **in order**.
- `asyncio.Semaphore(n)` with `async with` caps concurrency.
- `async with asyncio.timeout(seconds)` raises `TimeoutError`.

### What you'll do
Run the first cells: three 0.2-second calls finish in about 0.2 seconds. Then do both tasks.

## Task 1
Write `async bounded_map(fn, items, limit)` returning `await fn(item)` for every item, in input order, with at most `limit` running at once.

**Check expects** exactly 4 at once for a limit of 4.

## Task 2
Write `async gather_limited(ids, fetch, limit, timeout)`. Same limit, plus each call gets its own `timeout`. A call that times out or raises `ConnectionError` gives `None` in its place; the others are unaffected.
