## 1
### Idea: do not wait in a thread

Imagine a single waiter at a busy Bengaluru breakfast joint. A bad waiter takes one table's order, walks to the kitchen, and **stands there** until the dosa is ready, then serves it, then takes the next table's order. Forty tables, one waiter, hopeless. A good waiter takes an order, drops it at the kitchen, and moves on to the next table. When the kitchen rings a bell for "table 7's dosa is ready", the waiter collects it and serves it. One waiter can look after dozens of tables, because **most of the time is spent waiting on the kitchen, not working**.

That's **asynchronous I/O** with an **event loop**. The caption: *"Most server time is waiting for the network. Register interest and do something else meanwhile."* The picture shows `event loop`, `OS readiness (epoll, kqueue)` and `sockets`, with arrows `loop>os` and `os>net`.

### Where a server's time goes

A typical web request:

```
parse request           0.05 ms   (CPU)
call the database       12 ms     (waiting)
call a cache            1 ms      (waiting)
call another service    40 ms     (waiting)
format response         0.1 ms    (CPU)
```

About **99.7%** of the request is waiting on other machines. With a thread per request, a thread sits parked for 53 ms to do 0.15 ms of work. For 10,000 concurrent connections (the **C10K problem**, named in 1999) you'd need 10,000 threads, each with its own stack, scheduling cost and memory. Heavy.

### The alternative: ask the OS to tell you

Operating systems offer a way to say *"watch these sockets; tell me which are ready."*

| OS | Mechanism |
|---|---|
| Linux | **epoll** (and newer **io_uring**) |
| macOS / BSD | **kqueue** |
| Windows | **IOCP** (completion ports) |
| Older | `select`, `poll` (slower with many sockets) |

The program **registers interest** ("tell me when socket 42 has data to read"), then asks the OS: *"block until any of my sockets is ready, and return the list."* A single thread can watch **tens of thousands** of sockets at a cost proportional to the number *ready*, not the number registered (that's epoll's improvement over `select`).

### The event loop

```
while True:
    ready = os.wait_for_events(timeout=next_timer)     # one blocking call for ALL connections
    for event in ready:
        run the code waiting on that event             # briefly
    run timers that are due
```

That's it: a loop that waits for the OS, then runs the small piece of code interested in each ready event, then goes back. **One thread, no locks needed for state touched only on the loop**, because only one piece of code runs at a time.

### What it looks like in code

```python
import asyncio

async def handle(reader, writer):
    data = await reader.read(1024)            # "wait" here, but the loop does other work meanwhile
    writer.write(b"echo: " + data)
    await writer.drain()
    writer.close()

async def main():
    server = await asyncio.start_server(handle, "0.0.0.0", 8000)
    async with server:
        await server.serve_forever()

asyncio.run(main())
```

One thread can serve thousands of such connections concurrently. Node.js, Nginx, Redis (network layer), Netty, Go's runtime poller, Rust's tokio, and Python's `asyncio` are all built on this.

### Concurrency versus parallelism

- **Concurrency:** many tasks *in progress* at once (interleaved)
- **Parallelism:** many tasks *executing* at the same instant (multiple cores)

An event loop gives **concurrency without parallelism**: one core, thousands of overlapping waits. It's ideal for I/O-bound work and useless for CPU-bound work (step 4).

### When it's a good fit

| Good fit | Poor fit |
|---|---|
| Many connections, mostly idle (chat, WebSockets, proxies, gateways) | CPU-heavy computation (image processing, ML inference) |
| Fan-out to many downstream calls | Code using blocking libraries throughout |
| Latency-sensitive I/O proxies | Small apps where threads are simpler and the load is modest |

### Reading the diagram

Three boxes: `event loop`, `OS readiness (epoll, kqueue)` and `sockets`, connected by `loop>os` and `os>net`. **The loop never touches a socket directly while waiting; it asks the OS, and the OS watches the sockets.** Say what a thread-per-connection server would do with the time the loop spends inside the OS call.

### What an interviewer will push on

*"What is async I/O and why use it?"* "Servers spend most of their time waiting on the network, so instead of parking a thread per connection, one event loop registers interest with the OS (epoll, kqueue) and runs the code for whichever sockets become ready. One thread can handle tens of thousands of mostly idle connections with far less memory and switching than thread-per-connection."

*"Concurrency versus parallelism?"* "Concurrency is many tasks in progress, interleaved; parallelism is tasks running simultaneously on several cores. An event loop is concurrent but not parallel."

> **New words**
> - **Asynchronous I/O:** starting an operation and continuing without waiting for it.
> - **Event loop:** a loop that waits for events and runs their handlers.
> - **epoll / kqueue / IOCP:** OS facilities that report which sockets are ready.
> - **C10K problem:** serving 10,000 concurrent connections efficiently.
> - **Readiness:** a socket having data to read or room to write.
> - **Concurrency / parallelism:** interleaved versus simultaneous execution.

### Check yourself

**1. Why is a thread per connection wasteful for a proxy?**
Each thread sits idle waiting for the network while holding a stack and adding scheduling cost.

**2. What does epoll let one thread do?**
Watch thousands of sockets and be told which ones are ready.

## 2
### Coroutines: pause at await

Writing code as callbacks ("when this is ready, run that") gets messy, so languages added **coroutines**. The caption: *"Each task runs until it awaits, then returns control to the loop."* The `changes` line reads `+ one thread, many tasks`. The picture adds `task 1`, `task 2`, `task 3`, each linked to the loop (`t1>loop`, `t2>loop`, `t3>loop`).

### The idea

A **coroutine** is a function that can **pause itself** and be **resumed later**, keeping its local variables. In Python it's declared with `async def`, and it pauses at an `await`:

```python
async def fetch_user(uid):
    row = await db.fetch_one("SELECT ... WHERE id=$1", uid)     # pause here until the DB replies
    profile = await http.get(f"/profiles/{uid}")                # pause again
    return merge(row, profile)
```

It reads like ordinary sequential code, but each `await` means: *"I can't continue until this finishes; **loop, go run something else**, and wake me when it's done."*

### A trace with three tasks on one thread

```
t=0   loop starts task 1 → runs until `await db...` → hands back control
t=0   loop starts task 2 → runs until `await http...` → hands back
t=0   loop starts task 3 → runs until `await db...` → hands back
      (all three are now waiting; the loop sleeps in epoll)
t=12  DB replies for task 1 → loop resumes task 1 → runs till its next await
t=13  DB replies for task 3 → loop resumes task 3 ...
t=40  HTTP reply for task 2 → loop resumes task 2 ...
```

Three requests in flight, one thread, and total time ≈ the **longest** wait, not the sum. In picture terms, `t1>loop`, `t2>loop` and `t3>loop` are the three tasks yielding to the loop.

### Starting several things at once

```python
async def dashboard(uid):
    user, orders, recs = await asyncio.gather(          # start all three, wait for all
        fetch_user(uid),
        fetch_orders(uid),
        fetch_recs(uid),
    )
    return render(user, orders, recs)
```

If each takes 40 ms, `gather` finishes in about 40 ms; awaiting them one by one takes 120 ms. A common mistake is to write `await a(); await b(); await c()` when they are independent.

```python
# slow: sequential
x = await a(); y = await b()
# fast: concurrent
x, y = await asyncio.gather(a(), b())
```

### What `async` and `await` actually are

- Calling `fetch_user(1)` does **not run** it; it returns a **coroutine object** (a paused computation)
- `await coroutine` runs it **inline** until it hits an await on something that isn't ready, then suspends the *whole chain* and returns control to the loop
- `asyncio.create_task(coro)` **schedules** it to run concurrently, returning a `Task` (like a future) that you can await later
- The loop resumes a task when whatever it awaited completes

Under the hood, Python coroutines are generators that `yield` control; JavaScript uses promises; C# compiles `async` methods into state machines; Rust's `async fn` is a state machine polled by an executor; Kotlin has `suspend` functions; Go's goroutines look like threads but are multiplexed by the runtime and park on I/O.

### Cooperative scheduling: the key property

Tasks switch **only at `await`**. The loop never interrupts a task in the middle of a statement (unlike OS threads, which can be pre-empted anywhere). That means:

- **Between two awaits, your code runs alone**, so a read-modify-write with no await in between is atomic with respect to other tasks. This is why many shared-state bugs vanish (but see step 6)
- A task that **never awaits** (a long computation) **never gives control back**, so everything else stalls (step 4)

### Cost: tiny

| | OS thread | Coroutine / task |
|---|---|---|
| Memory | 8 MB reserved stack (about 100 KB touched) | ~1–2 KB (Python), a few KB (Go, 2 KB start) |
| Create | ~50 µs | ~1–5 µs |
| Switch | ~2–10 µs (kernel) | ~0.2–1 µs (user space) |
| Practical count | Thousands | **Hundreds of thousands or millions** |

That's why one process can hold a million idle WebSockets with async but not with threads.

### Function colouring: the price

An `async def` can only be awaited from another `async def`. Async spreads up the call chain ("function colouring"): a sync function can't call an async one without bridging (`asyncio.run`, or a thread). Libraries come in two flavours (`requests` vs `httpx`/`aiohttp`; `psycopg2` vs `asyncpg`), and you must pick the async one inside async code (step 4's trap). This split is the main reason some languages (Go, Java with virtual threads) avoid async/await and instead make threads cheap.

### Reading the diagram

Three tasks each point at the `event loop`. **Each arrow is a task handing control back at an `await`; the loop then chooses another task or goes to the OS.** Say what a task is doing between its first and second `await`, and what the other two are doing meanwhile.

### What an interviewer will push on

*"How does `await` work?"* "A coroutine runs until it awaits something not yet ready; it then suspends, keeping its local state, and returns control to the event loop, which runs other tasks. When the awaited operation completes, the loop resumes the coroutine where it left off. Scheduling is cooperative: switches only happen at awaits."

*"How do I run two independent calls concurrently?"* "Start both and wait together, `asyncio.gather` or creating tasks, rather than awaiting one after the other, which would make them sequential."

> **New words**
> - **Coroutine:** a function that can pause and resume, keeping its state.
> - **`await`:** pause until a result is ready, letting the loop run others.
> - **Task:** a scheduled coroutine (like a future).
> - **Cooperative scheduling:** tasks yield voluntarily at defined points.
> - **`gather`:** run several awaitables concurrently and collect results.
> - **Function colouring:** async-ness spreading through call chains.

### Check yourself

**1. When can the event loop switch from one task to another?**
Only when the running task reaches an `await` (cooperative scheduling).

**2. How long do three independent 40 ms calls take with `gather`?**
About 40 ms, not 120 ms.

## 3
### Resume: ready events wake tasks

What happens between "task awaits" and "task continues"? The caption: *"The operating system reports which sockets are ready; the loop resumes their tasks."*

### The cycle, step by step

Following one request, `await reader.read()`:

1. The task calls `read`. No data has arrived yet, so the call can't finish
2. The runtime **registers** the socket with the OS poller ("tell me when socket 17 is readable") and creates a **future** representing the pending read
3. The task **suspends** on that future; control returns to the loop
4. The loop picks another ready task, or if none, calls `epoll_wait(...)`, **sleeping** until the OS reports something (or a timer is due)
5. A packet arrives. The OS marks socket 17 readable, and `epoll_wait` returns it
6. The loop sets the future's result (reads the bytes) and **schedules** the waiting task to run
7. The task **resumes** right after its `await`, with the data in hand

```
task:  read() ──register fd 17──▶ suspend
loop:         ... runs other tasks ...  ──epoll_wait──▶ sleeps
OS:                                      packet arrives → fd 17 ready
loop:  wake task ──────────────────────────────────────▶ resume, data in hand
```

### The loop in more detail

A simplified loop in Python:

```python
import selectors, heapq, time, collections

class MiniLoop:
    def __init__(self):
        self.sel = selectors.DefaultSelector()       # epoll/kqueue under the hood
        self.ready = collections.deque()              # callbacks ready to run now
        self.timers = []                              # heap of (when, callback)

    def call_soon(self, cb):
        self.ready.append(cb)

    def call_later(self, delay, cb):
        heapq.heappush(self.timers, (time.monotonic() + delay, cb))

    def run_forever(self):
        while True:
            # how long may we sleep? until the next timer, or not at all if work is ready
            timeout = 0 if self.ready else (
                max(0, self.timers[0][0] - time.monotonic()) if self.timers else None)
            for key, mask in self.sel.select(timeout):    # ONE blocking call for all sockets
                self.call_soon(key.data)                  # callback registered for this socket
            now = time.monotonic()
            while self.timers and self.timers[0][0] <= now:
                self.call_soon(heapq.heappop(self.timers)[1])
            for _ in range(len(self.ready)):              # run the ready callbacks once each
                self.ready.popleft()()
```

That's essentially what `asyncio`, Node's libuv and tokio do, with more care. Notice: **one thread, one blocking call per iteration, and all the work happens in short callbacks.**

### Why it scales

- **Idle connections cost almost nothing:** a registered socket sits in the kernel's table; no thread, no stack
- `epoll_wait` returns **only the ready** sockets: cost is proportional to activity, not to connection count
- The loop does work only when there is work

```
100,000 connections, 500 active per second:
  thread-per-connection: 100,000 threads (≈ 100 GB reserved stacks, constant switching)
  event loop: one thread; each iteration handles the ~few ready sockets
```

### Readiness versus completion

Two models:

- **Readiness-based** (epoll, kqueue): the OS says "socket is *ready*; now you call `read`", and it won't block. The runtime does the actual read
- **Completion-based** (IOCP, **io_uring**): you submit "read into this buffer" and the OS tells you when it's **done**. Fewer system calls; io_uring can batch many operations in shared rings, improving throughput

Both look the same to your `await`.

### Files are different

Regular **disk files** are always "ready" as far as epoll is concerned (it doesn't help with them), so reading a file may block a thread. Runtimes handle this by running file I/O on a **helper thread pool** (libuv does; Python's `asyncio` uses `run_in_executor` or the `aiofiles` library). io_uring can do true async file I/O on Linux. Likewise **DNS lookups** (`getaddrinfo`) are blocking calls often pushed to a thread pool.

### Timers

`await asyncio.sleep(2)` registers a **timer** with the loop instead of blocking: the loop simply won't run that task before 2 s have passed, and meanwhile continues with other work. The earliest timer decides how long `epoll_wait` may sleep (see `timeout` above). This is also how timeouts work:

```python
try:
    async with asyncio.timeout(2):
        data = await slow_call()
except TimeoutError:
    ...
```

### Fairness and ordering

The loop usually runs ready tasks **in the order they became ready** (FIFO), one chunk at a time. A task that awaits something already complete may or may not yield (implementation-specific); `await asyncio.sleep(0)` explicitly yields control for one loop iteration, which is useful in long loops to be polite.

### Multi-core: one loop per core

One loop uses one core. To use many cores:

- Run **several processes**, each with its own loop (Nginx workers, `gunicorn` with `uvicorn` workers, Node `cluster`), with the OS or a load balancer spreading connections (`SO_REUSEPORT`)
- Or **a loop per thread** (tokio's multi-thread runtime, Netty's event-loop groups), sharing nothing between loops, or work-stealing between them
- Go's runtime does this automatically: many goroutines multiplexed over `GOMAXPROCS` OS threads, each integrated with the network poller

### Reading the diagram

Three tasks, the loop, the OS readiness box and the sockets. **When the socket's arrow `os>net` fires, the loop's arrow `loop>os` returns, and the right task's arrow `t#>loop` flips from waiting to running.** Say which component actually sleeps when nothing is ready, and which does the waiting for each socket.

### What an interviewer will push on

*"How does the loop know when to resume a task?"* "The task registers interest in an I/O event with the OS poller and suspends. The loop's single blocking call (epoll or kqueue) returns the sockets that became ready; the loop completes the matching futures and schedules the tasks waiting on them. Timers work the same way, with the next timer bounding how long the loop may sleep."

*"How do you use several cores?"* "An event loop uses one core, so I run one loop per core, either as separate processes behind a load balancer or as a loop per thread in runtimes that support it, rather than sharing one loop between threads."

> **New words**
> - **Poller (`epoll_wait`):** the call that blocks until a registered event is ready.
> - **Readiness-based / completion-based I/O:** told "ready to read" versus told "read finished".
> - **io_uring:** Linux's batched completion-based I/O interface.
> - **Timer heap:** the loop's priority queue of scheduled callbacks.
> - **`SO_REUSEPORT`:** lets several processes accept on one port.
> - **libuv:** the C library behind Node's loop.

### Check yourself

**1. What does the loop do when no task is ready?**
It blocks in the OS poller until a socket is ready or the next timer is due.

**2. Why are regular files handled differently from sockets?**
epoll reports them as always ready, so file I/O can still block; runtimes use a helper thread pool for them.

## 4
### Blocking: the frozen loop

The great danger of the model. The caption: *"A synchronous sleep, file read or heavy calculation stops every task at once."* The callout: *"One `time.sleep` in a coroutine stalls the whole server."*

### Why one blocking call freezes everything

The loop and **all** tasks share one thread. A task runs until it awaits. If it calls something that blocks the thread, the loop cannot run, so **no other task can run**, not even to answer a health check.

```python
async def handler(request):
    time.sleep(2)                    # BLOCKS THE THREAD: the entire server is frozen for 2 seconds
    return Response("done")
```

With 1,000 concurrent clients, each request freezes the server for 2 s, so the 1,000th waits **2,000 seconds**. Correct code awaits:

```python
async def handler(request):
    await asyncio.sleep(2)           # the loop runs other tasks during these 2 s
    return Response("done")
```

### Common blocking traps

| Blocking call | Why it blocks | Async replacement |
|---|---|---|
| `time.sleep()` | Freezes the thread | `await asyncio.sleep()` |
| `requests.get()` | Synchronous HTTP | `httpx.AsyncClient`, `aiohttp` |
| `psycopg2`, `pymysql`, sync ORM calls | Blocking DB driver | `asyncpg`, `aiomysql`, async SQLAlchemy |
| `open().read()` on big files | Disk I/O | `aiofiles`, or `run_in_executor` |
| `subprocess.run()` | Waits for the child | `asyncio.create_subprocess_exec` |
| `socket.recv()` (blocking) | Waits for data | Use asyncio streams |
| `threading.Lock().acquire()` | Waits for another thread | `asyncio.Lock`; avoid cross-thread locks in coroutines |
| `json.loads(huge_string)`, regex on huge input, `sorted(big_list)` | **CPU**, no waiting needed | Offload to a process/thread |
| Hashing passwords (bcrypt) | CPU for 100 ms+ | Offload to an executor |
| Large `pandas`/`numpy` ops | CPU | Offload |
| Logging to a slow sink, sync Redis client | Blocking I/O | Async client |

**CPU-bound work blocks just as much as I/O.** A 300 ms JSON parse or image resize in a handler is a 300 ms freeze for every connection.

### Spotting it

Symptoms: latency spikes for **all** requests at once, health checks failing, `p50` fine but `p99` terrible, CPU at 100% on one core (while the others idle), timers firing late.

Tools:

- **Debug mode:** `asyncio.run(main(), debug=True)` (or `PYTHONASYNCIODEBUG=1`) logs any callback that takes longer than `slow_callback_duration` (0.1 s by default): *"Executing <Task ...> took 2.001 seconds"*
- **Loop-lag metric:** schedule a task every 100 ms that records how late it actually ran; alert if lag > 50 ms

```python
async def monitor_lag(interval=0.1):
    while True:
        t0 = time.perf_counter()
        await asyncio.sleep(interval)
        lag = time.perf_counter() - t0 - interval
        loop_lag_seconds.observe(lag)              # healthy: ~0.001; a block shows as spikes
```

- **Profilers:** `py-spy dump`, Node's `--prof` or `clinic`, `blockage`/`aiodebug`; for Python, `BlockBuster` raises when a blocking call occurs inside the loop in tests
- **Code review rule:** any import of `requests`, `time.sleep`, `open(` in async code deserves a question

### A measured demonstration

```python
import asyncio, time

async def ticker():
    for i in range(5):
        print(f"tick {i} at {time.perf_counter() - t0:.1f}s")
        await asyncio.sleep(0.5)

async def blocker():
    await asyncio.sleep(1)
    time.sleep(2)                                   # blocks the whole loop

async def main():
    await asyncio.gather(ticker(), blocker())

t0 = time.perf_counter(); asyncio.run(main())
```

Ticks appear at 0.0 s and 0.5 s, then nothing until about 3.0 s, when the blocking `time.sleep` ends: the ticker was frozen for roughly two seconds although it asked only for half-second sleeps.

### Heavy loops that never yield

Even without blocking calls, a long loop with no `await` starves others:

```python
async def crunch(items):
    for x in items:                  # 10 million iterations, no await
        process(x)
```

Fixes: **offload** (next step), break into chunks with `await asyncio.sleep(0)` in between, or restructure.

### The mindset

> Inside the loop, every line should be either *fast* (microseconds) or an *await*.

Fast means no more than a millisecond or so of CPU. Anything slower belongs elsewhere.

### Reading the diagram

The loop, the OS box, three tasks and the sockets. **If `task 2` blocks, the arrow `t2>loop` never comes back, so tasks 1 and 3 keep their arrows pointing at a loop that isn't listening.** Say what the OS box is doing while the loop is stuck inside `time.sleep`.

### What an interviewer will push on

*"What's the biggest mistake in async code?"* "Blocking the event loop: calling a synchronous sleep, HTTP client, database driver, file read or a long CPU computation inside a coroutine. Everything shares one thread, so every other task stalls. I use async libraries, offload blocking and CPU work, and monitor loop lag."

*"How do you detect a blocked loop?"* "Debug mode logs slow callbacks, and I'd export a loop-lag metric: a periodic task measuring how late it runs. Symptoms are simultaneous latency spikes across all requests and one core pinned at 100%."

> **New words**
> - **Blocking call:** one that holds the thread until it finishes.
> - **Loop lag:** how late the loop runs a scheduled task.
> - **Slow callback:** a callback that holds the loop too long.
> - **Starvation (of tasks):** other tasks unable to run.
> - **`slow_callback_duration`:** asyncio debug threshold.

### Check yourself

**1. Why does a CPU-heavy computation freeze an async server just like `time.sleep`?**
Either one keeps the single loop thread busy, so no other task can run until it finishes.

**2. How can you measure loop lag?**
Schedule a task that sleeps a fixed interval and record how much later than that it actually resumes.

## 5
### Offload: send it elsewhere

You can't avoid blocking or CPU-heavy work entirely; so you move it off the loop thread. The caption: *"Run blocking calls in an executor and CPU work in processes."* The picture adds a `thread executor` box with an arrow `loop>exec`.

### Blocking calls: a thread pool

```python
import asyncio

def read_report(path):                        # ordinary blocking function
    with open(path, "rb") as f:
        return f.read()

async def handler():
    loop = asyncio.get_running_loop()
    data = await loop.run_in_executor(None, read_report, "/data/big.csv")
    # `None` = the default ThreadPoolExecutor; the loop keeps serving others while a worker thread reads
```

Python 3.9+ has the shortcut:

```python
data = await asyncio.to_thread(read_report, "/data/big.csv")
```

The coroutine **awaits a future**; a pool thread runs the blocking function; when it finishes, the result is delivered back to the loop thread (thread-safely via `call_soon_threadsafe`). The loop stays responsive.

This is the right tool for: blocking drivers with no async version, legacy libraries, file access, `subprocess` helpers, DNS.

### CPU work: a process pool

Threads don't help Python CPU work (the GIL). Use processes:

```python
from concurrent.futures import ProcessPoolExecutor
pool = ProcessPoolExecutor(max_workers=4)

async def thumbnail(image_bytes):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(pool, resize, image_bytes)   # runs in another process, on another core
```

Arguments and results are **pickled** and copied between processes, so keep them small (pass a path or an id, not 50 MB). In languages without a GIL (Go, Java, Rust), a thread pool is fine for CPU work, but still a **separate, bounded** one, not the loop's own threads.

### Sizing and bounding the executors

An unbounded stream of `run_in_executor` calls just moves the queue into the pool; remember everything from the thread-pool lesson:

- The default executor has `min(32, cpu + 4)` threads. Give blocking work its **own** pool, sized for it
- Bound concurrency with an `asyncio.Semaphore` so thousands of tasks don't all pile into a 16-thread pool
- Use timeouts: `await asyncio.wait_for(loop.run_in_executor(...), 5)` stops *waiting*, but the thread keeps running (cancellation is cooperative)

```python
limit = asyncio.Semaphore(8)

async def safe_read(path):
    async with limit:
        return await asyncio.to_thread(read_report, path)
```

### Using async libraries is better

If an async driver exists, use it; it needs no thread per call:

| Instead of... | Use |
|---|---|
| `requests` + `to_thread` | `httpx.AsyncClient` / `aiohttp` |
| `psycopg2` + `to_thread` | `asyncpg` / `psycopg` async mode |
| `redis-py` sync | `redis.asyncio` |
| `boto3` | `aioboto3` / `aiobotocore` |
| Sync file reads | `aiofiles` (a thread pool underneath!) or `anyio.Path` |

`to_thread` is the escape hatch for the rest.

### Going the other way: calling async from threads

A worker thread that needs to schedule work on the loop must use the **thread-safe** API:

```python
asyncio.run_coroutine_threadsafe(coro, loop)        # from another thread
loop.call_soon_threadsafe(callback)                 # NOT loop.call_soon (not thread-safe)
```

Touching the loop's data structures from another thread without these is a data race.

### Another option: separate the services

For heavy CPU (model inference, video transcoding), a dedicated worker service fed by a queue (the producer–consumer lesson) is often cleaner than process pools inside the web process: scale and deploy them independently, and the web tier stays pure I/O.

```
async API server ──▶ [queue] ──▶ CPU workers (separate processes/machines) ──▶ result store ──▶ API/notify
```

### Other ecosystems

| Platform | Offload idiom |
|---|---|
| **Node.js** | `worker_threads` for CPU; libuv's thread pool (default 4 threads) handles fs, crypto, DNS (size via `UV_THREADPOOL_SIZE`) |
| **Java** | Virtual threads make blocking cheap; or a dedicated `ExecutorService`; Netty's `EventExecutorGroup` for blocking handlers |
| **Go** | Goroutines; blocking calls park only their goroutine; CPU work just runs in more goroutines |
| **Rust (tokio)** | `tokio::task::spawn_blocking` for blocking calls; `rayon` for CPU |
| **C# / .NET** | `Task.Run` offloads to the thread pool; `ConfigureAwait` details |

### Check the result of offloading

After moving work off the loop, the loop-lag metric (previous step) should return to ~1 ms, and throughput should rise. If the thread pool queue then becomes the bottleneck, size it or add a semaphore; the problem has moved, not vanished.

### Reading the diagram

A `thread executor` box now hangs off the `loop` (`loop>exec`). **The loop hands the blocking call across that arrow and carries on; the result returns as a completed future.** Say what type of pool you'd put in that box for a CPU-heavy Python function, and why.

### What an interviewer will push on

*"What do you do with blocking or CPU-heavy work in an async service?"* "Move it off the loop: blocking calls into a thread pool via `to_thread` or `run_in_executor`, CPU-bound Python into a process pool or a separate worker service. I bound those pools with semaphores and timeouts, and prefer an async library when one exists."

*"Does a timeout cancel the work in the thread?"* "No. `wait_for` stops the coroutine waiting, but the thread keeps running; I'd rely on the library's own timeouts or a cancellation flag."

> **New words**
> - **Executor:** a pool that runs functions for the loop (`run_in_executor`).
> - **`to_thread`:** asyncio helper to run a function in a thread.
> - **`spawn_blocking`:** tokio's equivalent.
> - **Pickling:** serialising objects to send across processes.
> - **`call_soon_threadsafe`:** the safe way to schedule work on the loop from another thread.

### Check yourself

**1. Which executor for a blocking database driver, and which for image resizing in Python?**
A thread pool for the driver; a process pool for the CPU-bound resize.

**2. Why bound the executor with a semaphore?**
Thousands of tasks could pile into a small pool, moving the queue and the delay rather than removing them.

## 6
### Races: still possible

Async removes many races but not all. The caption: *"Between two awaits you are alone; across one, anything may change. Use async locks around such sections."*

### What's safe

Because tasks switch only at `await`, a stretch of code with no await runs **atomically** with respect to other tasks on the same loop:

```python
counter = 0
async def inc():
    global counter
    counter += 1            # read, add, write: no await in between → no other task can interleave
```

No lock is needed for this, unlike threads, where the same line can lose updates (the race-conditions lesson). It's why simple async code often needs no mutexes.

### What's not safe: state across an await

```python
balance = 100

async def withdraw(amount):
    global balance
    if balance >= amount:                 # (1) check
        await audit_log("withdraw", amount)    # (2) yields to the loop: others run now!
        balance -= amount                 # (3) act on a stale check
```

Two tasks call `withdraw(80)` at the same moment:

```
Task A: check (100 ≥ 80 ✓) → await audit_log ...  → suspended
Task B: check (100 ≥ 80 ✓) → await audit_log ...  → suspended      ← balance still 100
Task A resumes: balance = 20
Task B resumes: balance = -60                                       ← overdrawn
```

The same **check-then-act** race as with threads, only the interleaving points are the `await`s. Rule: *any invariant that spans an await can be broken by another task running in between.*

### The cures

**1. Don't await in the middle of the critical section.** Restructure so the check and update happen together, and do the slow thing before or after:

```python
async def withdraw(amount):
    global balance
    if balance < amount:
        raise Insufficient()
    balance -= amount                     # check and act with no await between: atomic
    await audit_log("withdraw", amount)   # after
```

**2. An async lock** where an await inside the section is unavoidable:

```python
lock = asyncio.Lock()

async def withdraw(amount):
    global balance
    async with lock:                      # other tasks wait here (suspended, not blocking the thread)
        if balance >= amount:
            await audit_log("withdraw", amount)
            balance -= amount
```

`asyncio.Lock` suspends waiters instead of blocking the thread. **Never use `threading.Lock` for this** in coroutines: if the holder awaits while another task on the same thread tries to acquire it, the thread blocks forever (the holder can't run to release): a deadlock that freezes the loop.

**3. Single-owner tasks.** Have one task own the state and others send messages through an `asyncio.Queue`: ownership instead of locks (producer–consumer lesson).

**4. Database-level protection** (`SELECT ... FOR UPDATE`, version columns, atomic `UPDATE ... SET balance = balance - 80 WHERE balance >= 80`), which also works across several processes, where an in-process lock does not.

### Other async-specific hazards

| Hazard | Explanation | Fix |
|---|---|---|
| **Cache stampede** | 100 tasks all find a key missing and all fetch it | Single flight: store the in-flight task per key and let others await it |
| **Forgotten tasks** | `asyncio.create_task(f())` with no reference: the task may be garbage-collected mid-run (the loop holds only a weak reference), and its exception is lost | Keep a set of references; use a `TaskGroup`; add a done-callback to log |
| **Cancellation at any await** | `CancelledError` is raised at the current await; `finally` blocks run, but a cancelled `await` in cleanup may be interrupted too | Keep cleanup short; shield critical cleanup (`asyncio.shield`) |
| **Unawaited coroutine** | `fetch()` without `await` creates a coroutine and does nothing (a warning is logged) | Linters, tests, `-X dev` mode |
| **Shared mutable objects across awaits** | A list modified by one task while another iterates | Copy before iterating |
| **Multiple loops / threads** | Mixing loops or touching one from another thread | `run_coroutine_threadsafe` |

```python
# single flight in async
_inflight: dict[str, asyncio.Task] = {}

async def get_price(sym):
    if sym in cache:
        return cache[sym]
    task = _inflight.get(sym)
    if task is None:
        task = _inflight[sym] = asyncio.create_task(_fetch_and_store(sym))
        task.add_done_callback(lambda _: _inflight.pop(sym, None))
    return await task                       # everyone shares one fetch
```

### Multi-process and multi-instance: locks don't reach

In-process `asyncio.Lock` protects only tasks in **this** process. With four worker processes (or ten pods), two requests can race on the same database row, so correctness needs the database (transactions, row locks, unique constraints, optimistic version checks) or a distributed lock with a lease and fencing, not process memory.

### Testing async races

- Inject `await asyncio.sleep(0)` (a yield point) at suspicious places to force interleavings
- Run many tasks concurrently with `gather` against the shared object and assert invariants
- Use property tests or tools like `pytest-asyncio` with random scheduling

```python
async def test_no_overdraft():
    acct = Account(100)
    results = await asyncio.gather(*[acct.withdraw(80) for _ in range(10)], return_exceptions=True)
    assert acct.balance >= 0
    assert sum(r is None for r in results) == 1          # exactly one succeeded
```

### Reading the diagram

The picture is unchanged: three tasks, the loop, the executor and the sockets. **Each task's arrow back to the loop is an await, and each of those arrows is a gap in which the other two tasks may change shared state.** Say which line of the "withdraw" example corresponds to that arrow.

### What an interviewer will push on

*"Do you need locks in asyncio?"* "Less than with threads, because tasks switch only at await points, so code between awaits is atomic. But an invariant spanning an await can still be broken, as in check-then-act with an await in the middle. I'd avoid awaiting inside the critical section or use an `asyncio.Lock`, which suspends rather than blocks. And in-process locks don't help across processes: that needs the database or a distributed lock."

*"Why not use `threading.Lock` in a coroutine?"* "If a task holding it awaits and another task on the same thread tries to acquire it, the thread blocks, so the holder never resumes to release it: a deadlock that freezes the whole loop."

> **New words**
> - **Check-then-act across an await:** a decision made before a yield and used after it.
> - **`asyncio.Lock`:** a lock whose waiters suspend instead of blocking.
> - **Single flight:** one shared in-flight fetch per key.
> - **`asyncio.shield`:** protects an awaitable from cancellation.
> - **Unawaited coroutine:** a coroutine created but never run.
> - **Fencing token:** number checked by a resource to reject stale lock holders.

### Check yourself

**1. Why is `counter += 1` safe in a coroutine with no await?**
No other task can run between the read and the write, since switches happen only at awaits.

**2. When is an in-process async lock not enough?**
When several processes or machines act on the same data, so correctness needs database-level or distributed protection.

## 7
### Structure: no orphan tasks

Starting tasks is easy; **keeping track** of them is what separates robust async code from leaky code. The caption: *"A task group waits for all children and cancels siblings when one fails."* The callout: *"Choose async for very many mostly idle connections; choose threads or goroutines when simplicity matters more."*

### Unstructured concurrency: the orphan problem

```python
async def handler(request):
    asyncio.create_task(send_email(request.user))       # fire and forget
    asyncio.create_task(update_analytics(request))
    return Response("ok")
```

Questions with no good answer: What if `send_email` raises? (Lost, or logged as "Task exception was never retrieved".) What if the server shuts down while it runs? (Cancelled silently, or the loop closes under it.) What if the request is cancelled? (The tasks continue as **orphans**.) How many are running right now? (No idea.) Leaked tasks pile up, hold connections, hide errors.

### Structured concurrency

The principle (from Nathaniel Smith's "nurseries", Kotlin coroutine scopes, Java's `StructuredTaskScope`, Swift task groups): **a task may not outlive the scope that started it.** Child tasks live inside a block; the block doesn't exit until all children are done.

```python
async def dashboard(uid):
    async with asyncio.TaskGroup() as tg:                  # Python 3.11+
        t_user   = tg.create_task(fetch_user(uid))
        t_orders = tg.create_task(fetch_orders(uid))
        t_recs   = tg.create_task(fetch_recs(uid))
    # leaving the block means ALL three have finished (or been cancelled)
    return render(t_user.result(), t_orders.result(), t_recs.result())
```

Guarantees:

1. **Wait for all children** before leaving the block, so no orphans
2. **If one child fails**, the group **cancels the siblings** and raises an `ExceptionGroup` collecting the errors (no half-finished work running unseen)
3. **If the parent is cancelled** (timeout, client disconnect), all children are cancelled too
4. **Errors can't be lost**: they propagate to the parent

Compare with `gather`:

| | `asyncio.gather(*coros)` | `TaskGroup` |
|---|---|---|
| One child fails | Raises first error; **siblings keep running** (unless you handle it) | **Cancels siblings**, raises `ExceptionGroup` |
| Parent cancelled | Children cancelled (gather's own handling) | Children cancelled |
| Scope | A single expression | A block with clear lifetime |
| Tolerate failures | `return_exceptions=True` | Catch inside each child |

### Equivalents elsewhere

```go
g, ctx := errgroup.WithContext(parent)
g.Go(func() error { return fetchUser(ctx, uid) })
g.Go(func() error { return fetchOrders(ctx, uid) })
if err := g.Wait(); err != nil { return err }        // first error cancels ctx, so siblings stop
```

```java
try (var scope = new StructuredTaskScope.ShutdownOnFailure()) {      // Java 21+ preview/21+
    var user   = scope.fork(() -> fetchUser(uid));
    var orders = scope.fork(() -> fetchOrders(uid));
    scope.join().throwIfFailed();
    return render(user.get(), orders.get());
}
```

```kotlin
coroutineScope {                          // Kotlin: children cancelled if any fails
    val u = async { fetchUser(uid) }
    val o = async { fetchOrders(uid) }
    render(u.await(), o.await())
}
```

### Deliberately detached work

Sometimes you do want work to outlive the request (send an email after responding). Do it **explicitly and safely**:

- Hand it to a **background worker via a queue** (the producer–consumer lesson), which has its own lifecycle, retries, metrics and shutdown
- Or keep a **supervised set of tasks** owned by the application, not the request:

```python
background: set[asyncio.Task] = set()

def spawn(coro):
    task = asyncio.create_task(coro)
    background.add(task)                                  # strong reference so it isn't garbage-collected
    task.add_done_callback(background.discard)
    task.add_done_callback(log_if_failed)                 # never lose an exception
    return task

async def shutdown():
    await asyncio.gather(*background, return_exceptions=True)   # drain on exit
```

### Timeouts and deadlines in a scope

```python
async with asyncio.timeout(2.0):                          # 3.11+: applies to everything inside the block
    async with asyncio.TaskGroup() as tg:
        tg.create_task(a())
        tg.create_task(b())
```

On timeout, the children are cancelled and the block raises `TimeoutError`. Combined with a deadline passed to remote calls, the whole request has a bounded lifetime.

### Graceful shutdown for async servers

1. On `SIGTERM`, stop accepting new connections
2. Set a shutdown event; cancel or drain in-flight work, honouring a grace period
3. Await the background set; close connection pools and clients
4. Exit

Frameworks (uvicorn, aiohttp runners, ASGI lifespan events) provide hooks; use them.

### Choosing: async, threads or goroutines

The callout: *"Choose async for very many mostly idle connections; choose threads or goroutines when simplicity matters more."*

| Situation | Better fit | Reason |
|---|---|---|
| 100k idle WebSockets, chat, push, long-polling | **Async** (or goroutines) | Memory per connection is tiny |
| An API gateway or proxy: fan-out, mostly waiting | **Async** / goroutines | Cheap concurrency |
| A typical CRUD service at modest load (hundreds of rps) | **Threads** (sync framework) | Simplest; blocking libraries work; easy debugging |
| CPU-heavy work | **Processes / threads** in a no-GIL language | Async doesn't help |
| Team unfamiliar with async, or heavy use of blocking libraries | **Threads** | Fewer pitfalls (function colouring, blocked loop) |
| Java 21+ | **Virtual threads** | Write blocking-style code, get async scalability |
| Go | **Goroutines** | Async scalability, no `async` keyword |
| Mixed | Async front, thread/process workers behind | Offload (step 5) |

Async buys **scalability in connection count**, at the price of a more demanding programming model: colouring, loop blocking hazards, harder stack traces, library fragmentation. If you don't need ten thousand simultaneous waits, threads are often the better engineering choice.

### Summary of the lesson

| Step | The point |
|---|---|
| Idea | Most time is waiting; one loop watches many sockets via epoll/kqueue |
| Coroutines | `await` pauses a task and lets others run; cooperative switching; tiny cost |
| Resume | The loop blocks in the OS poller and resumes tasks whose events are ready |
| Blocking | Any blocking or CPU-heavy call freezes every task |
| Offload | Thread pool for blocking calls, process pool/worker service for CPU |
| Races | Safe between awaits, not across them; async locks; databases for cross-process |
| Structure | Task groups, no orphans, errors propagate, cancellation cascades |

### The whole answer, in one minute

> "Servers spend most of their time waiting on the network, so instead of a thread per connection, an event loop registers sockets with the OS poller, epoll or kqueue, and runs whichever coroutine's I/O became ready. A coroutine runs until it awaits, then returns control to the loop, so one thread can interleave tens of thousands of mostly idle connections at tiny memory cost. The model is cooperative, which brings two rules: never block the loop, because one synchronous sleep, driver call or long computation freezes every task, so blocking work goes to a thread pool and CPU work to processes; and remember that between two awaits you're alone but across one anything can change, so invariants spanning an await need an async lock or a restructure, and in-process locks don't protect across processes. I use task groups for structured concurrency, so children never outlive their scope and a failure cancels siblings. I'd pick async for very many idle connections and threads or goroutines when simplicity matters more."

### Reading the diagram

The final diagram has every part: loop, OS poller, three tasks, executor and sockets. **A task group is a boundary drawn around the three tasks: nothing leaves it until all three arrows have returned, and one failing arrow cancels the other two.** Say which box of the diagram you would give a worker process to, to handle a CPU-heavy job.

### What an interviewer will push on

*"When would you choose async over threads?"* "When I have very many mostly idle connections, such as WebSockets or a proxy, where thread-per-connection memory and switching would dominate. For a modest-load CRUD service, a thread pool with blocking libraries is simpler and less error-prone, and on the JVM virtual threads give the scalability without the programming model."

*"What is structured concurrency?"* "A task can't outlive the scope that started it: a task group waits for all its children, cancels siblings when one fails, propagates errors to the parent and cancels everything when the parent is cancelled. It prevents orphan tasks and lost exceptions."

> **New words**
> - **Structured concurrency:** child tasks are confined to the scope that created them.
> - **Task group / nursery / scope:** the block that owns child tasks.
> - **`ExceptionGroup`:** several exceptions raised together.
> - **Orphan task:** a task that outlives and escapes its creator.
> - **Fire and forget:** starting work with no tracking of its result.
> - **Virtual thread:** a lightweight JVM thread (Java 21).
> - **Lifespan events (ASGI):** startup and shutdown hooks of an async server.

### Check yourself

**1. What does a `TaskGroup` do when one child raises?**
It cancels the sibling tasks and raises an `ExceptionGroup` once all have stopped.

**2. Name a case where threads beat async.**
A modest-load CRUD service using blocking libraries, or CPU-heavy work, where async adds complexity without benefit.

**3. Why keep a strong reference to a background task?**
The loop keeps only a weak reference, so an unreferenced task may be garbage-collected mid-run and its exception lost.
