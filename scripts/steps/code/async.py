import asyncio
import time

async def fetch(name, seconds, limit):
    async with limit:                      # at most 10 requests in flight
        await asyncio.sleep(seconds)       # yields to the event loop instead of blocking it
        return name

async def main():
    start, limit = time.time(), asyncio.Semaphore(10)
    results = await asyncio.gather(*(fetch(i, 0.05, limit) for i in range(100)))
    print(f"{len(results)} requests, 10 at a time: {time.time() - start:.1f} s on one thread")
    try:
        async with asyncio.timeout(0.1):   # cancel what takes too long
            await asyncio.sleep(5)
    except TimeoutError:
        print("slow call cancelled after 0.1 s")

asyncio.run(main())
