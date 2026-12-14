## What async is for

Coroutines let one thread manage thousands of waiting operations. They do not make computation faster. Calling a coroutine function creates an object; nothing runs until it is awaited or wrapped in a task. `await a(); await b()` runs one after the other; creating tasks or using a task group runs them together.

## Structured concurrency

`asyncio.TaskGroup` (3.11) waits for all its tasks, cancels the rest if one fails and raises the failures as an `ExceptionGroup`. `asyncio.timeout` bounds a block. Cancellation arrives as `CancelledError` at an `await`; clean up in `finally` and let it propagate.

A task created with `create_task` and not referenced can be garbage collected before it finishes, and its exception is reported only as a warning. Keep a reference or use a group.

## Blocking calls

A synchronous HTTP client, `time.sleep`, or heavy parsing stops every coroutine. Use async libraries, `asyncio.to_thread` for blocking calls, and a process pool for CPU work.

## Worked example: bounded fan-out

```python
import asyncio

async def fetch_all(ids, fetch, limit=10, timeout=5.0):
    gate = asyncio.Semaphore(limit)

    async def one(i):
        async with gate:
            try:
                async with asyncio.timeout(timeout):
                    return i, await fetch(i), None
            except (TimeoutError, ConnectionError) as e:
                return i, None, e

    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(one(i)) for i in ids]
    return [t.result() for t in tasks]
```

The semaphore limits pressure on the service being called. Each call has its own timeout. Expected failures are returned as values, so one bad item does not cancel the rest, while an unexpected error still cancels the group.

## Decisions and trade-offs

- **Async, threads or processes?** Async suits very many waiting operations; threads suit moderate concurrency with blocking libraries; processes suit computation.
- **Async spreads**: an async function can only be awaited from async code, which shapes the whole program.
- **All or partial results?** Decide which failures are fatal.

## How it fails

- A blocking call freezing the event loop, so unrelated requests time out.
- Unlimited `gather` over 100,000 items exhausting connections.
- Swallowing `CancelledError`, so timeouts and shutdown stop working.
- Shared state changed between two `await` points by another coroutine.

## In production

Enable asyncio debug mode in testing to report slow callbacks. Measure event loop delay; it is the clearest sign that something blocks. Set limits on every pool and queue, give every outbound call a timeout, and on shutdown stop accepting work, wait a bounded time for tasks and then cancel.

## Debugging it

A coroutine that "did nothing" was probably never awaited; Python warns about it. A program that stalls with low CPU is usually waiting on something without a timeout. A program where everything slows at once has a blocking call on the event loop; running with asyncio's debug mode reports slow callbacks. Exceptions from a task nobody awaited appear late or not at all, so keep references to tasks and collect their results, or use a task group.

## Testing it

Drive code with fake coroutines that sleep briefly, fail, or never return. Assert the concurrency limit by counting how many are inside at once. Give every test an overall timeout so a deadlock fails instead of hanging. Check cancellation: when the caller is cancelled, are children stopped and connections released?

## Cancellation and timeouts

Cancellation arrives as `CancelledError` at an `await`. Clean up in `finally` and let it propagate; catching and ignoring it breaks timeouts and shutdown. Put a deadline on the whole operation, not only on each call, or ten retries each within their own limit can take far longer than the user will wait.

## Interview follow-ups

**Threads, processes or asyncio?** asyncio for many waiting operations with async libraries, threads for blocking libraries, processes for CPU-heavy work in pure Python.

**Is asyncio parallel?** One thread runs one coroutine at a time. It overlaps waiting, not computing.

**Do you still need locks?** Yes, when a read and a write of shared state are separated by an `await`.

**How do you limit load on a dependency?** A semaphore or a fixed number of workers reading from a bounded queue.

## Under load

Unbounded concurrency is the usual failure. Starting ten thousand tasks at once opens ten thousand connections, exhausts a pool or trips a rate limit, and every request then times out together. Bound the number in flight, bound the queue in front of it, and decide what happens when the queue is full: wait, reject or drop. Watch event loop delay as a metric, because it rises as soon as something blocks. Move CPU-heavy work to a process pool, and plan shutdown so that in-flight work either finishes within a deadline or is recorded for retry.

## Check yourself

What is printed, and after how long, if two one-second sleeps are awaited one after the other, and if they are gathered? What happens to the second task when the first raises inside a task group? Why does `time.sleep` in one coroutine delay all the others? If you can answer all three and then add a timeout and a concurrency limit to a fan-out, you have what most services need.

Last, say how you would hand a blocking library call to a thread with `asyncio.to_thread`, and what that does not fix: the call still cannot be cancelled once it has started.
