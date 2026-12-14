# %% [task] Harder: bounded and fault tolerant
# Write `async gather_limited(ids, fetch, limit, timeout)`: at most `limit` calls at once, each with its
# own timeout. Return results in order, with `None` for a call that timed out or raised `ConnectionError`.
# %% [starter]
import asyncio

async def gather_limited(ids, fetch, limit, timeout):
    return await asyncio.gather(*(fetch(i) for i in ids))
# %% [solution]
import asyncio

async def gather_limited(ids, fetch, limit, timeout):
    gate = asyncio.Semaphore(limit)

    async def one(i):
        async with gate:
            try:
                async with asyncio.timeout(timeout):
                    return await fetch(i)
            except (TimeoutError, ConnectionError):
                return None

    return await asyncio.gather(*(one(i) for i in ids))
# %% [check]
import asyncio
running, peak = 0, 0
async def fetch(i):
    global running, peak
    running += 1
    peak = max(peak, running)
    try:
        await asyncio.sleep(5 if i == 3 else 0.01)
        if i == 5:
            raise ConnectionError
        return i
    finally:
        running -= 1
out = await asyncio.wait_for(gather_limited(range(8), fetch, 3, 0.1), 2)
assert out == [0, 1, 2, None, 4, None, 6, 7], out
assert peak == 3, peak
