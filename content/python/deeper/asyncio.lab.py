# %% [lab] 30 | Fan out, politely
# Labs allow `await` at the top level, as notebooks do.
# %%
import asyncio, time

async def call(name, seconds):
    await asyncio.sleep(seconds)
    return name

start = time.perf_counter()
print(await asyncio.gather(call("a", 0.2), call("b", 0.2), call("c", 0.2)))
round(time.perf_counter() - start, 1)
# %%
try:
    async with asyncio.timeout(0.1):
        await call("slow", 1)
except TimeoutError:
    print("gave up")
# %% [task] A bounded map
# Write `async bounded_map(fn, items, limit)` returning `fn(item)` for each item **in order**, with at
# most `limit` running at once.
# %% [starter]
async def bounded_map(fn, items, limit):
    return [await fn(i) for i in items]
# %% [solution]
async def bounded_map(fn, items, limit):
    gate = asyncio.Semaphore(limit)

    async def one(item):
        async with gate:
            return await fn(item)

    return await asyncio.gather(*(one(i) for i in items))
# %% [check]
running, peak = 0, 0
async def work(i):
    global running, peak
    running += 1
    peak = max(peak, running)
    await asyncio.sleep(0.02)
    running -= 1
    return i * 2
out = await bounded_map(work, range(12), 4)
assert list(out) == [i * 2 for i in range(12)], "Keep the input order"
assert peak == 4, f"Exactly 4 should run at once, saw {peak}"
