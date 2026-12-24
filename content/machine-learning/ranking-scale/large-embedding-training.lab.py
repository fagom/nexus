# %% [lab] 45 | Huge id spaces
# %%
import numpy as np

rng = np.random.default_rng(0)
accesses = rng.zipf(1.3, 100_000)
accesses = accesses[accesses < 1_000_000]
len(accesses), len(np.unique(accesses))
# %% [task] Shard the table and cache the hot rows
# Write `shard(row_id, shards)` with a stable hash, so the same id always maps to the same shard and ids
# spread evenly, and `hit_rate(accesses, size)`: the share of accesses served by a cache holding the `size`
# most frequent ids.
# %% [starter]
def shard(row_id, shards):
    return 0

def hit_rate(accesses, size):
    return 0.0
# %% [solution]
import hashlib

def shard(row_id, shards):
    return int.from_bytes(hashlib.md5(str(int(row_id)).encode()).digest()[:4], "big") % shards

def hit_rate(accesses, size):
    _, counts = np.unique(accesses, return_counts=True)
    return float(np.sort(counts)[::-1][:size].sum() / len(accesses))
# %% [check]
sizes = np.bincount([shard(i, 8) for i in range(8000)], minlength=8)
assert sizes.min() > 800 and sizes.max() < 1200, sizes
assert shard(42, 8) == shard(np.int64(42), 8)
assert hit_rate(np.array([1, 1, 1, 2, 3]), 1) == 0.6
assert hit_rate(accesses, 1000) > 0.7, "A tiny cache serves most accesses because of the skew"
