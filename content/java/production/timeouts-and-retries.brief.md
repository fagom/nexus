### What this is about
Retries help with a blip and hurt in an outage: every caller tripling its traffic keeps the service down. **Backoff**, random delay and a **retry budget** prevent that.

### What you need to know
- Exponential backoff: `base`, `2×base`, `4×base`, up to a cap.
- **Jitter**: sleep a random time up to that ceiling, so callers don't retry together.
- A budget limits retries as a share of all calls.
- Only retry errors that may be temporary.

### What you'll do
Run the first cell to see jittered delays. Then do the task.

## Task 1
Complete `Retrier`'s `call(action)`.
- Retry only `Transient`, at most `maxAttempts` tries.
- Before retry `n`, sleep `random.applyAsLong(min(cap, base * 2^(n-1)))`.
- Across all calls on this object, allow a retry only while `retries < 3 + calls / 10`.
- When you give up, rethrow.
