### What this is about
Extending a class ties you to how it works inside. **Wrapping** it behind the same interface does not, and lets you add behaviour such as retries to any implementation.

### What you need to know
- `implements Sender` promises the interface's methods.
- The wrapper holds an `inner` object and delegates to it (the **decorator** pattern).
- A method that succeeds simply returns.
- Keep the last exception so you can throw it.

### What you'll do
Run the first cell to see why subclassing is fragile. Then do the task.

## Task 1
Complete `RetryingSender(Sender inner, int attempts)`, which `implements Sender`.
- `send(message)` calls `inner.send` up to `attempts` times **in total**.
- Return as soon as one call succeeds.
- If all fail, throw the **last** exception.
