## The model

An event loop owns many tasks. A task runs until it reaches something it must wait for, registers interest with the operating system, and yields. The loop asks the OS which operations are ready and resumes those tasks. One thread can hold tens of thousands of open connections this way, because a waiting task costs only a small object.

It is cooperative scheduling. Nothing preempts a task, which gives both the simplicity (no interleaving between awaits) and the main danger (a task that never awaits stops everything).

## Coroutines

```python
async def handle(req):
    user = await db.fetch_user(req.user_id)     # yields here
    orders = await db.fetch_orders(user.id)     # and here
    return render(user, orders)
```

Calling an async function creates a coroutine that does nothing until awaited or scheduled. Sequential awaits run one after another; to overlap independent ones, start them together with `gather` or a task group. Forgetting that is a common performance bug.

## Blocking the loop

Anything synchronous that takes long (a sleep, a blocking database driver, parsing a huge document, a CPU-heavy loop) freezes every task on that loop. Use async-native libraries, or push the call to a thread with `asyncio.to_thread`, and CPU work to a process pool. Debug modes and loop-lag metrics reveal offenders.

## Races still exist

Only one task runs at a time, so single statements between awaits cannot be interrupted. Across an await, other tasks run. This is still a bug:

```python
if balance >= amount:
    await audit.log(amount)      # someone else withdraws here
    balance -= amount
```

Keep check and update together with no await between them, or hold an `asyncio.Lock`.

## Structured concurrency

Fire-and-forget tasks outlive the request that created them, hide exceptions and are awkward to cancel. A task group ties child tasks to a scope: the scope does not end until all children have finished, and one failure cancels the rest. Add a limit (a semaphore) on fan-out so one request cannot open ten thousand connections, and a timeout on the whole group.

## Cancellation

In asyncio, cancelling a task raises `CancelledError` at its next await. Let it propagate; catching and swallowing it breaks timeouts. Use `finally` to release resources.

## The other two languages

Go gives each request a goroutine and writes blocking-style code; the runtime does the event loop underneath. Java 21's virtual threads take the same route, while older reactive frameworks and `CompletableFuture` chains express the callback style explicitly. The trade is between a visible suspension point in the code, and ordinary code where any call might park. Either way, bound concurrency and set deadlines.
