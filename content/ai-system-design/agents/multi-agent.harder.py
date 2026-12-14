# %% [task] Harder: one worker fails
# Write `async orchestrate(tasks, worker, limit, timeout)`: run `await worker(task)` for all tasks with at
# most `limit` at once. Return `(results, failed)`: results by task for successes, failed tasks sorted.
# A slow or raising worker must not lose the others.
# %% [starter]
import asyncio

async def orchestrate(tasks, worker, limit, timeout):
    values = await asyncio.gather(*(worker(t) for t in tasks))
    return dict(zip(tasks, values)), []
# %% [solution]
import asyncio

async def orchestrate(tasks, worker, limit, timeout):
    gate, results, failed = asyncio.Semaphore(limit), {}, []

    async def one(task):
        async with gate:
            try:
                results[task] = await asyncio.wait_for(worker(task), timeout)
            except Exception:
                failed.append(task)

    await asyncio.gather(*(one(t) for t in tasks))
    return results, sorted(failed)
# %% [check]
import asyncio
live, peak = 0, 0
async def worker(t):
    global live, peak
    live += 1
    peak = max(peak, live)
    try:
        await asyncio.sleep(3 if t == "slow" else 0.01)
        if t == "bad":
            raise RuntimeError
        return t.upper()
    finally:
        live -= 1
out = await asyncio.wait_for(orchestrate(["a", "bad", "slow", "b", "c"], worker, 2, 0.2), 2)
assert out == ({"a": "A", "b": "B", "c": "C"}, ["bad", "slow"]), out
assert peak <= 2
