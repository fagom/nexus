### What this is about
Training is split across many machines, each computing on its own slice, and the results combined. Do it carelessly and you train a slightly different model. Failures are routine, so you also choose how often to save.

### What you need to know
- **Data parallelism**: split the batch, compute a gradient per shard, combine (**all-reduce**).
- A shard's gradient is a mean, so combine **weighted by shard size**.
- **Young's approximation** for the checkpoint interval: `sqrt(2 × save_time × mean_time_between_failures)`.

### What you'll do
Run the first cell for data and the full-batch `grad`. Then do both tasks.

## Task 1
Write `parallel_grad(w, X, y, workers)`: split with `np.array_split`, compute each shard's gradient and combine so the result equals `grad(w, X, y)` even when shards differ in size.

Write `checkpoint_interval(save_s, mtbf_s)` with the formula above.

## Task 2
Write `combine(grads, counts)`: average the gradients weighted by their sample counts.
- Ignore workers with a count of 0.
- Raise `ValueError` if none remain.
- Raise `FloatingPointError` if a gradient you would use contains `nan` or infinity.
