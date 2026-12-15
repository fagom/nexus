### What this is about
You cannot safely force a thread to stop; you **interrupt** it and it co-operates. A service shutting down must finish the work it already accepted.

### What you need to know
- `interrupt()` sets a flag, and makes blocking calls such as `take()` throw `InterruptedException`.
- Swallowing that exception means the thread never stops.
- `BlockingQueue.take()` waits for an item; `poll()` returns null at once if empty.
- Restore the flag with `Thread.currentThread().interrupt()`.

### What you'll do
Run the first cell to see an interrupt handled. Then do the task.

## Task 1
Fix `Worker`, a `Runnable`.
- It takes items from the queue and adds each, upper-cased, to `done`.
- When interrupted it processes everything **already queued** and then returns.
