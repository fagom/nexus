# %% [lab] 40 | Data parallelism in one process
# %%
import numpy as np

rng = np.random.default_rng(0)
X, y = rng.normal(size=(800, 4)), rng.normal(size=800)
w = np.zeros(4)

def grad(w, X, y):
    return 2 * X.T @ (X @ w - y) / len(y)

grad(w, X, y).round(3)
# %% [task] Shard, compute, all-reduce
# Write `parallel_grad(w, X, y, workers)` that splits the rows into `workers` shards (sizes may differ),
# computes each shard's gradient and combines them so the result equals the full-batch gradient. Write
# `checkpoint_interval(save_s, mtbf_s)` = `sqrt(2 · save · MTBF)` (Young's approximation).
# %% [starter]
def parallel_grad(w, X, y, workers):
    return np.mean([grad(w, a, b) for a, b in zip(np.array_split(X, workers), np.array_split(y, workers))], axis=0)

def checkpoint_interval(save_s, mtbf_s):
    return mtbf_s
# %% [solution]
def parallel_grad(w, X, y, workers):
    parts = zip(np.array_split(X, workers), np.array_split(y, workers))
    return sum(grad(w, a, b) * len(b) for a, b in parts) / len(y)

def checkpoint_interval(save_s, mtbf_s):
    return (2 * save_s * mtbf_s) ** 0.5
# %% [check]
for n in (1, 3, 7, 16):
    assert np.allclose(parallel_grad(w, X, y, n), grad(w, X, y)), f"Unequal shards need weighting (workers={n})"
assert abs(checkpoint_interval(60, 14400) - (2 * 60 * 14400) ** 0.5) < 1e-6
