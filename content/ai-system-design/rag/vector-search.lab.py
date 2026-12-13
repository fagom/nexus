# %% [lab] 35 | Exact search versus an IVF index
# %%
import numpy as np

rng = np.random.default_rng(0)
centres = rng.normal(0, 5, (20, 16))
data = centres[rng.integers(0, 20, 4000)] + rng.normal(0, 1, (4000, 16))
queries = data[rng.choice(4000, 50)] + rng.normal(0, 0.3, (50, 16))

def exact(q, k=5):
    return np.argsort(((data - q) ** 2).sum(1))[:k]

exact(queries[0])
# %% [task] Search only a few lists
# `centroids` come from a few rounds of k-means (given). Write `search(q, nprobe, k=5)` that scans only the
# vectors in the `nprobe` lists with the nearest centroids, returning `(ids, scanned_count)`.
# %% [starter]
centroids = data[rng.choice(4000, 32, replace=False)]
for _ in range(5):
    assign = ((data[:, None] - centroids[None]) ** 2).sum(2).argmin(1)
    centroids = np.array([data[assign == i].mean(0) if (assign == i).any() else centroids[i] for i in range(32)])

def search(q, nprobe=4, k=5):
    return exact(q, k), len(data)
# %% [solution]
centroids = data[rng.choice(4000, 32, replace=False)]
for _ in range(5):
    assign = ((data[:, None] - centroids[None]) ** 2).sum(2).argmin(1)
    centroids = np.array([data[assign == i].mean(0) if (assign == i).any() else centroids[i] for i in range(32)])

def search(q, nprobe=4, k=5):
    lists = np.argsort(((centroids - q) ** 2).sum(1))[:nprobe]
    ids = np.flatnonzero(np.isin(assign, lists))
    return ids[np.argsort(((data[ids] - q) ** 2).sum(1))[:k]], len(ids)
# %% [check]
def recall(nprobe):
    found = scanned = 0
    for q in queries:
        ids, n = search(q, nprobe)
        found += len(set(ids) & set(exact(q))); scanned += n
    return found / 250, scanned / 50
r1, s1 = recall(1); r8, s8 = recall(8); r32, _ = recall(32)
assert r32 == 1.0, "Probing every list must equal exact search"
assert r8 > 0.9 and s8 < 2500 and s1 < s8 and r1 <= r8, (r1, s1, r8, s8)
