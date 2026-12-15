### What this is about
Java frees objects that nothing reachable refers to. A "leak" is therefore something still holding a reference, very often a listener list that only grows.

### What you need to know
- **Reachable** objects are never collected.
- An `AutoCloseable` returned from `subscribe` gives callers a way to unregister.
- Changing an `ArrayList` while looping over it throws `ConcurrentModificationException`.
- `CopyOnWriteArrayList` iterates over a snapshot.

### What you'll do
Run the first cell to see collections counted. Then do the task.

## Task 1
Fix `Bus`:
- `subscribe(listener)` returns an `AutoCloseable` that removes it; closing twice is harmless
- a listener may unsubscribe during `publish`, without errors or missed listeners
- `size()` is the number still subscribed
