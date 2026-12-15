### What this is about
A page needs data from three services. Call them **at once**, fail if an essential one fails, and don't let an optional one slow everything down.

### What you need to know
- `supplyAsync(supplier, executor)` starts work immediately.
- `thenCombine` joins two results.
- `completeOnTimeout(value, time, unit)` and `exceptionally` supply fallbacks.
- For blocking calls use your own executor, such as virtual threads, not the common pool.

### What you'll do
Run the first cell: two 200 ms calls take about 200 ms. Then do the task.

## Task 1
Write `static CompletableFuture<String> load(Supplier<String> user, Supplier<String> orders, Supplier<String> ads)` in `Page`, giving `"user|orders|ads"`.
- All three start immediately.
- A failing `user` or `orders` fails the result.
- `ads` that fails or takes over 100 ms becomes `"none"`.
