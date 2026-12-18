## 1
### Coroutine: define and await

Think of a **cook in a small kitchen** preparing a thali. She puts rice on the stove and, instead of staring at it for twenty minutes, chops vegetables; while the dal simmers she rolls rotis. She is one person doing many things **by never idly waiting**: whenever one task is waiting on heat, she switches to another. Asynchronous Python is a kitchen with one cook. Calls that mostly *wait*, for a network reply, a database or an LLM, don't block the program; the cook moves on to other work and returns when the answer arrives.

The caption: *"`async def` creates a coroutine; `await` runs it and waits."* The picture shows one box: `caller`.

### Why it matters: most of the time is waiting

Consider a program that asks a language model for a summary of three documents. Each call takes about one second, nearly all of it spent **waiting** for the remote server; your CPU is idle.

```python
import time, requests

def summarise(doc):
    return requests.post(URL, json={"text": doc}).json()     # blocks ~1 s

start = time.perf_counter()
results = [summarise(d) for d in docs]                        # one after another
print(time.perf_counter() - start)                            # ~3 s
```

Sequential waiting wastes two seconds. This is **I/O-bound** work (limited by waiting for input/output, not by computation). Asyncio lets the waits overlap. (For **CPU-bound** work, such as number crunching, asyncio does not help: that needs multiple processes or native code.)

### Three ways to do many things at once in Python

| Approach | How | Best for | Cost |
|---|---|---|---|
| **asyncio** | One thread; tasks voluntarily yield at `await` | Thousands of concurrent network calls (LLM requests, web scraping, API servers) | Needs async-aware libraries; "colour" of functions |
| **Threads** (`threading`, `ThreadPoolExecutor`) | OS threads; the GIL lets only one run Python bytecode at a time but I/O releases it | A handful of blocking calls using non-async libraries | Memory per thread; locking bugs |
| **Processes** (`multiprocessing`, `ProcessPoolExecutor`) | Separate interpreters | CPU-bound work using many cores | Start-up and data-copying cost |

(The **GIL**, the global interpreter lock in standard CPython, is why threads don't speed up pure-Python computation; newer free-threaded builds relax this.)

### Coroutines: `async def` and `await`

```python
import asyncio

async def fetch_price(item):
    await asyncio.sleep(1)               # stand-in for a network call: "wait 1 s, but let others run"
    return {"chai": 15, "samosa": 20}[item]

async def main():
    price = await fetch_price("chai")    # run it, pause main until it finishes
    print(price)

asyncio.run(main())                      # start the event loop and run main() to completion
```

Definitions:

- **`async def`** defines a **coroutine function**. Calling it does **not** run the body; it returns a **coroutine object** (a paused computation), like calling a generator function
- **`await`** runs a coroutine (or other awaitable) and **suspends the current coroutine until it finishes**, giving control back to the event loop meanwhile
- **`asyncio.run(main())`** creates the event loop, runs the top-level coroutine, and closes the loop. Call it once, at the entry point

The classic mistake:

```python
async def main():
    price = fetch_price("chai")          # forgot await: price is a coroutine object, nothing ran!
    # RuntimeWarning: coroutine 'fetch_price' was never awaited
```

### Awaiting alone is still sequential

```python
async def main():
    a = await fetch_price("chai")        # 1 s
    b = await fetch_price("samosa")      # another 1 s: starts only after the first finished
    # total ≈ 2 s
```

`await` means "wait for this to complete before continuing", so two awaits in a row run one after the other. The concurrency comes from step 2 (starting several before waiting).

### Which functions can be awaited? "Colour"

Only inside an `async def` can you use `await`. A normal function can't await; it can start the loop with `asyncio.run`. This splits code into "async" and "sync" worlds: async code must call blocking functions carefully, because **a blocking call freezes the whole event loop** (the single cook stops cooking everything else):

```python
async def bad():
    time.sleep(2)                        # BLOCKS the loop: nothing else runs for 2 s
    requests.get(url)                    # same problem: a blocking library
async def good():
    await asyncio.sleep(2)               # yields to the loop
    await client.get(url)                # an async library (httpx.AsyncClient, aiohttp, the async OpenAI/Anthropic clients)
```

When you must call blocking code, push it to a thread: `await asyncio.to_thread(blocking_function, arg)`.

### What can be awaited

| Awaitable | Meaning |
|---|---|
| Coroutine (`fetch_price("chai")`) | Run it now and wait |
| **Task** (`asyncio.create_task(coro)`) | Already scheduled to run in the background; await later |
| **Future** | A placeholder for a result |

Libraries expose async versions: `httpx.AsyncClient`, `aiohttp`, `asyncpg`, `aiofiles`, `motor`, and the async clients of LLM SDKs (`AsyncAnthropic`, `AsyncOpenAI`; LangChain's `ainvoke`, `astream`).

### Async iteration and context managers

```python
async with httpx.AsyncClient() as client:           # async setup/teardown
    response = await client.get(url)

async for chunk in llm.astream("hello"):            # consume a stream of tokens as they arrive
    print(chunk, end="")
```

`async for` iterates an **async iterator** (an async generator, the previous lesson's idea with `await` inside).

### Reading the diagram

One box: `caller`. **The caller is the coroutine that starts things and then awaits; the later boxes will show the event loop that actually runs the waiting calls, but the call and the await are what you write.** Say what `fetch_price("chai")` returns if you forget the `await`.

### What an interviewer will push on

*"What is the difference between a coroutine and a function?"* "Calling an `async def` function returns a coroutine object without running the body; it runs only when awaited or scheduled on the event loop, and `await` suspends it until the awaited work completes, letting other coroutines run."

*"When is asyncio the right tool?"* "For many concurrent I/O-bound operations such as network calls, LLM requests or API servers, on one thread with no locks; it doesn't speed up CPU-bound work, and blocking calls inside async code freeze the loop."

> **New words**
> - **Asynchronous:** not waiting idly; other work proceeds meanwhile.
> - **Coroutine:** a function defined with `async def`, resumable at `await`.
> - **`await`:** suspend until an awaitable completes.
> - **`asyncio.run`:** starts the event loop for a top-level coroutine.
> - **I/O-bound:** limited by waiting for input/output.
> - **GIL:** CPython's lock allowing one thread to run bytecode at a time.
> - **`asyncio.to_thread`:** runs blocking code in a thread.
> - **Awaitable:** something you can `await`.

### Check yourself

**1. What does calling `async def f()` as `f()` do?**
It returns a coroutine object; the body doesn't run until awaited or scheduled.

**2. Why is `time.sleep` harmful inside a coroutine?**
It blocks the whole event loop, so no other task can run.

## 2
### Gather: overlap the waiting

The caption: *"Three one-second calls take about one second together."* The picture adds `event loop` and `task A`: `caller → event loop → task A`.

### The event loop: the one cook

The **event loop** is the scheduler at the centre of asyncio. It keeps a list of tasks and runs them one at a time **on a single thread**; whenever a task hits `await` on something that must wait (a network reply, a sleep), the loop **parks** that task and runs another ready one. When the awaited event happens, the task becomes ready again.

```
event loop (one thread)
  ├─ task A: runs until `await call_llm()` → parked (waiting for network)
  ├─ task B: runs until `await call_llm()` → parked
  ├─ task C: runs until `await call_llm()` → parked
  └─ all three network requests are in flight at the same time
        …1 second later A's reply arrives → A resumes, finishes
```

Because only one task runs at a time and switches happen only at `await`, there's no data race on ordinary variables (**cooperative multitasking**). The flip side: a task that never awaits (a long computation) hogs the loop.

### `asyncio.gather`: run several together

```python
import asyncio, time

async def fetch_price(item):
    await asyncio.sleep(1)
    return item, {"chai": 15, "samosa": 20, "jalebi": 30}[item]

async def main():
    start = time.perf_counter()
    results = await asyncio.gather(
        fetch_price("chai"),
        fetch_price("samosa"),
        fetch_price("jalebi"),
    )
    print(results)                                   # [('chai', 15), ('samosa', 20), ('jalebi', 30)]
    print(f"{time.perf_counter() - start:.1f}s")      # 1.0s, not 3.0s

asyncio.run(main())
```

`gather` wraps each coroutine in a **task** (scheduled immediately), then waits for all, returning the results **in the order you passed them**. Three one-second waits overlap, so the total is about one second. With 100 items it's still about one second (limits permitting): that is why asyncio is the standard tool for fanning out LLM calls.

For a list: `await asyncio.gather(*(fetch_price(i) for i in items))`.

### Errors in `gather`

By default, if one coroutine raises, `gather` propagates the **first** exception to you immediately, but **the other tasks keep running** in the background (surprising). Options:

```python
results = await asyncio.gather(*coros, return_exceptions=True)   # exceptions come back as values in the list
for r in results:
    if isinstance(r, Exception):
        log_failure(r)
```

### `TaskGroup`: structured concurrency (Python 3.11+)

A more disciplined alternative: tasks created inside the group are guaranteed to finish (or be cancelled) before the `async with` block exits:

```python
async def main():
    async with asyncio.TaskGroup() as tg:
        t1 = tg.create_task(fetch_price("chai"))
        t2 = tg.create_task(fetch_price("samosa"))
    # here BOTH are done
    print(t1.result(), t2.result())
```

If any task fails, the group **cancels the rest** and raises an `ExceptionGroup` (handle with `except*`). No orphan tasks are left running: easier to reason about than `gather`.

### Tasks: start now, await later

```python
async def main():
    task = asyncio.create_task(fetch_price("chai"))   # starts running in the background immediately
    other_work = await do_something_else()            # meanwhile, do something else
    item, price = await task                            # now wait for the background result
```

Keep a reference to every task you create (the loop holds only weak references: an unreferenced task can be garbage-collected mid-flight). Don't "fire and forget" without storing them.

### Processing results as they finish

```python
async def main():
    coros = [fetch_price(i) for i in ["chai", "samosa", "jalebi"]]
    for finished in asyncio.as_completed(coros):
        item, price = await finished          # whichever completes first
        print(item, price)
```

Good for showing progressive results or stopping at the first success.

### Mixing with blocking code

```python
async def main():
    text = await asyncio.to_thread(Path("big.txt").read_text)      # run blocking I/O in a worker thread
    digest = await loop.run_in_executor(process_pool, heavy_cpu_function, text)   # CPU work in a process pool
```

### Timing comparison: the numbers

| Approach | 100 calls of 1 s each |
|---|---|
| Sequential `for` loop | ≈ 100 s |
| `ThreadPoolExecutor(max_workers=10)` | ≈ 10 s |
| `asyncio.gather` (unlimited) | ≈ 1 s (if the server accepts it) |
| `asyncio.gather` with a limit of 20 at a time (step 3) | ≈ 5 s |

(The last row leads to step 3: unlimited fan-out can hammer a remote API into rate-limit errors.)

### How LLM applications use this

An evaluation that scores 200 answers with a judge model, a RAG pipeline retrieving from several indexes at once, an agent calling several tools in the same step, a server handling many chat requests: all are "wait on remote service" patterns that asyncio overlaps. LangChain's `abatch`, `ainvoke` and `astream`, and LangGraph's async nodes and streaming, are built on exactly these primitives. The observability module's tracing wraps them.

### Pitfalls

| Pitfall | Consequence / fix |
|---|---|
| Forgetting `await` | Coroutine never runs (warning); the result is a coroutine object |
| `asyncio.run()` inside a running loop (Jupyter, notebooks, FastAPI handlers) | `RuntimeError`: in a notebook use `await main()` directly; inside handlers just `await` |
| Blocking calls in coroutines | Freezes everything; use async libraries or `to_thread` |
| Starting thousands of tasks at once | Memory and remote rate limits: bound with a semaphore |
| Shared mutable state | Safe between awaits, but a read-modify-write that spans an `await` can interleave: use `asyncio.Lock` |
| Swallowed task exceptions | An exception in a never-awaited task is only logged at exit: await tasks or use `TaskGroup` |
| Mixing sync libraries (`requests`) | Switch to `httpx` async, or `to_thread` |

### Reading the diagram

Three boxes: `caller`, `event loop` and `task A`. **The caller hands several tasks to the event loop, and the loop interleaves them on one thread, running each until it awaits and then switching, which is why waiting calls overlap even though only one line of Python runs at any instant.** Say how long three one-second calls take under `gather`, and why.

### What an interviewer will push on

*"How does `asyncio.gather` make three one-second calls take one second?"* "It schedules each coroutine as a task on the event loop; each starts, hits an await on network I/O and is parked, so all three requests are in flight concurrently, and the loop resumes each when its reply arrives; the total is about the longest wait, not the sum."

*"What are the advantages of `TaskGroup` over `gather`?"* "Structured concurrency: all tasks created in the group finish or are cancelled before the block exits, one failure cancels the siblings and raises an `ExceptionGroup`, so no tasks are left running in the background."

> **New words**
> - **Event loop:** the scheduler running tasks on one thread.
> - **Task:** a coroutine scheduled to run concurrently.
> - **`asyncio.gather`:** runs awaitables together and collects results.
> - **`TaskGroup`:** structured concurrency for tasks.
> - **Cooperative multitasking:** tasks switch only at `await`.
> - **`as_completed`:** yields results as they finish.
> - **`ExceptionGroup` / `except*`:** several exceptions handled together.
> - **`return_exceptions=True`:** gather returns errors as values.

### Check yourself

**1. When can the event loop switch between tasks?**
Only when the running task reaches an `await` on something that waits.

**2. What does `gather` do if one coroutine raises, by default?**
Propagates the first exception, while the other tasks keep running.

## 3
### Limit: semaphores and timeouts

The caption: *"`asyncio.Semaphore` caps concurrency and `asyncio.timeout` caps waiting."* The picture's last box: `task B`.

### Unlimited concurrency is a bug

If you have 5,000 documents to summarise, `gather(*[summarise(d) for d in docs])` starts 5,000 requests at once. Consequences: the provider replies with **429 Too Many Requests**, you exhaust file descriptors or connection limits, memory balloons, and one slow batch makes timeouts everywhere. We want concurrency **bounded**: say, at most 10 in flight.

### `asyncio.Semaphore`: a limited number of permits

Think of a **restaurant with 10 tables**. Customers (tasks) may come in only when a table is free; the others wait at the door. A semaphore holds a counter of permits:

```python
import asyncio

sem = asyncio.Semaphore(10)                      # at most 10 at a time

async def summarise(doc):
    async with sem:                              # acquire a permit (wait if none); release on exit
        return await call_llm(doc)               # at most 10 of these run at once

async def main():
    results = await asyncio.gather(*(summarise(d) for d in docs))
```

All 5,000 coroutines are created, but only ten at a time pass the `async with sem:` line; each finishing frees a permit for the next. Throughput is about `limit ÷ latency` requests per second: with a limit of 10 and 1-second calls, ≈ 10 per second, so 5,000 documents take ≈ 500 seconds. Tune the limit to what the provider's rate limit and your budget allow.

Create the semaphore **inside** the running loop (or in `main`), not at import time, to avoid binding to the wrong loop on older Python versions.

### Rate limits: requests per minute

A semaphore bounds *concurrency*; providers also limit *rate* (requests or tokens per minute). Combine with a small sleep or a token bucket, or a library (`aiolimiter`), and add **retry with backoff** for 429/5xx errors (the decorators lesson's `retry`, adapted for async):

```python
async def call_with_retry(coro_fn, attempts=4):
    for attempt in range(attempts):
        try:
            return await coro_fn()
        except RateLimitError:
            if attempt == attempts - 1:
                raise
            await asyncio.sleep(2 ** attempt + random.random())      # exponential backoff with jitter
```

(The Java track's retry lessons, in Python: backoff, jitter, budgets.)

### `asyncio.timeout`: cap the waiting

Remote calls can hang. Never wait without a bound:

```python
async def main():
    try:
        async with asyncio.timeout(5):                 # Python 3.11+
            result = await call_llm(doc)
    except TimeoutError:
        result = None                                   # give up: use a fallback
```

When the time is up, asyncio **cancels** the awaiting task by raising `CancelledError` inside it and converts it to `TimeoutError` at the `async with` boundary. Another form for a single awaitable: `await asyncio.wait_for(call_llm(doc), timeout=5)`. Timeouts can be nested; the shorter one wins. Set them per call (so one stuck call can't hang the batch) *and* around the whole operation.

### Cancellation

Tasks can be cancelled: `task.cancel()` raises `asyncio.CancelledError` at the task's next `await`. Rules:

- **Don't swallow `CancelledError`** (`except Exception` in Python 3.8+ doesn't catch it, but a bare `except:` does). If you catch it to clean up, **re-raise** it
- Use `try/finally` (or `async with`) for clean-up that must happen on cancellation
- `TaskGroup` and `timeout` rely on cancellation to stop work; code that ignores it will hang them

```python
async def worker():
    try:
        await long_job()
    except asyncio.CancelledError:
        await cleanup()
        raise                               # essential: propagate the cancellation
```

### Putting it together: a robust fan-out

```python
import asyncio, random

async def process_all(docs, *, concurrency=10, per_call_timeout=20, attempts=3):
    sem = asyncio.Semaphore(concurrency)

    async def one(doc):
        async with sem:
            for attempt in range(attempts):
                try:
                    async with asyncio.timeout(per_call_timeout):
                        return await call_llm(doc)
                except (TimeoutError, RateLimitError):
                    if attempt == attempts - 1:
                        return None                                    # give up on this one, don't sink the batch
                    await asyncio.sleep(2 ** attempt + random.random())

    results = await asyncio.gather(*(one(d) for d in docs))
    failed = [d for d, r in zip(docs, results) if r is None]
    return results, failed
```

Properties: bounded concurrency; each call has a deadline; transient failures retried with jittered backoff; one failure doesn't cancel the batch; the caller learns which items failed. Note that the semaphore is held during backoff sleep here; releasing it before sleeping would let others proceed (a design choice).

### Producer–consumer with `asyncio.Queue`

For pipelines where work arrives over time, a fixed pool of workers pulling from a bounded queue gives both concurrency limit and **backpressure**:

```python
async def worker(name, queue):
    while True:
        doc = await queue.get()
        try:
            await handle(doc)
        finally:
            queue.task_done()

async def main():
    queue = asyncio.Queue(maxsize=100)                      # producers wait when the queue is full
    workers = [asyncio.create_task(worker(f"w{i}", queue)) for i in range(10)]
    for doc in docs:
        await queue.put(doc)                                # blocks if 100 are already waiting
    await queue.join()                                       # wait until all are processed
    for w in workers: w.cancel()
```

### Testing and debugging async code

- `pytest-asyncio` or `anyio` lets you write `async def test_...`
- Use fakes with `await asyncio.sleep(0)` to simulate yields, and **inject timeouts** (`asyncio.timeout(1)`) so a hung test fails rather than blocks CI
- `asyncio.run(main(), debug=True)` (or `PYTHONASYNCIODEBUG=1`) warns about slow callbacks and never-awaited coroutines
- Log with task names (`create_task(..., name="doc-17")`) and use the tracing tools of the observability module

### Choosing among concurrency tools, final summary

| Situation | Tool |
|---|---|
| Hundreds of concurrent network/LLM calls | asyncio with a semaphore |
| A few blocking calls in a sync program | `ThreadPoolExecutor` |
| CPU-bound number crunching | `ProcessPoolExecutor` / NumPy / native code |
| Simple script, 3 calls | Sequential, don't over-engineer |
| Streaming tokens to a user | `async for` over an async generator |

### The whole answer, in one minute

> "`async def` defines a coroutine; calling it returns a coroutine object, and `await` runs it, suspending the caller until it completes while the single-threaded event loop runs other ready tasks, so waiting on network or LLM calls overlaps without threads or locks, which is why three one-second calls under `asyncio.gather` take about one second. Gather schedules coroutines as tasks and returns results in order, `TaskGroup` gives structured concurrency in which failures cancel siblings and nothing is left running, and I never block the loop with `time.sleep` or sync libraries, using async clients or `asyncio.to_thread`. Because unlimited fan-out triggers rate limits, I bound concurrency with an `asyncio.Semaphore`, wrap every remote call in `asyncio.timeout`, retry transient errors with exponential backoff and jitter, let cancellation propagate by re-raising `CancelledError`, and use a bounded queue with worker tasks for backpressure. Asyncio helps I/O-bound work only; CPU-bound work needs processes."

### Reading the diagram

Four boxes: `caller`, `event loop`, `task A` and `task B`. **Both tasks hang off the same event loop, and the semaphore decides how many of them may be in their waiting calls at once, while the timeout decides how long each is allowed to wait.** Say what happens to the sixth call when the semaphore limit is five.

### What an interviewer will push on

*"How would you call an LLM API 5,000 times without hitting rate limits?"* "Use asyncio with a semaphore to cap concurrency at what the provider allows, a timeout on each call, retries with exponential backoff and jitter on 429 and transient errors, and optionally a rate limiter for requests per minute; collect failures separately so one bad item doesn't sink the batch."

*"What should you remember about cancellation?"* "Cancellation is delivered as `CancelledError` at an await, used by timeouts and task groups; code must not swallow it, should clean up in `finally` or `async with`, and re-raise if it catches it."

> **New words**
> - **Semaphore:** a counter limiting simultaneous holders.
> - **`asyncio.timeout` / `wait_for`:** cap how long to wait.
> - **Cancellation / `CancelledError`:** stopping a task at an await.
> - **Backpressure:** slowing producers when consumers are busy.
> - **`asyncio.Queue`:** an async queue for tasks.
> - **Rate limit:** the provider's cap on requests per period.
> - **Jitter:** random variation in the retry delay.
> - **Worker pool:** a fixed set of tasks pulling from a queue.

### Check yourself

**1. What does a semaphore of 10 do to 5,000 `async with sem:` blocks?**
Lets only ten run their body at a time; the rest wait for a permit.

**2. Why re-raise `CancelledError` after cleanup?**
Timeouts and task groups rely on cancellation propagating; swallowing it makes them hang or misbehave.
