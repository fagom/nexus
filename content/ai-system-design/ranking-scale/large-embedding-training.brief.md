### What this is about
Recommenders keep a vector for every user and item: too many for one machine. The table is split across servers, popular rows are cached and rare ids share one row.

### What you need to know
- A **stable hash** sends an id to the same shard in every process; Python's `hash` of strings does not.
- Access is **skewed**: a few ids get most requests, so a small cache goes far.
- Hash `str(int(row_id))`, so a NumPy integer and a plain one agree.
- An id seen once is not worth its own row.

### What you'll do
Run the first cell: 100,000 skewed accesses. Then do both tasks.

## Task 1
Write `shard(row_id, shards)`: a shard number from an `hashlib` hash, spreading ids evenly.

Write `hit_rate(accesses, size)`: the share of accesses served by a cache holding the `size` most frequent ids.

## Task 2
Write the class `Table(capacity, min_count)` with `row(key)`.
- Until a key has been seen `min_count` times it gets row 0, shared.
- Then it gets its own row, numbered from 1 up to `capacity`, and keeps it.
- With the table full, new keys stay on row 0.
