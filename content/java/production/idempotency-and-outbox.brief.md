### What this is about
Clients retry and networks duplicate. An **idempotency key** makes a repeated request harmless, and an **outbox** records events to publish so none are lost when the broker is down.

### What you need to know
- Store key → (request, result); a repeat returns the stored result.
- The same key with a different request is a bug in the caller.
- Publish first, remove **afterwards**: a failure then means retry, not loss.
- A queue (`Deque`) keeps order.

### What you'll do
Run the first cell to see duplicates skipped. Then do the task.

## Task 1
In `Orders`:
- `place(key, item)`: new key → new id from 1, and add `"order:<id>"` to the outbox. Same key and item → same id, nothing added. Same key, other item → `IllegalArgumentException`.
- `relay(publish)`: publish pending events in order, removing each after success. If `publish` throws, stop and keep it and the rest.
