# %% [lab] 45 | Memory arithmetic and product quantisation
# %%
import numpy as np

rng = np.random.default_rng(0)
data = rng.normal(size=(2000, 32))
data.nbytes
# %% [task] Compress the vectors
# Write `train(data, m=8, k=64, iters=5)` returning `m` codebooks (k-means on each sub-vector), `encode`
# returning `(n, m)` uint8 codes and `decode` returning approximate vectors.
# %% [starter]
def train(data, m=8, k=64, iters=5):
    return []

def encode(data, books):
    return data

def decode(codes, books):
    return codes
# %% [solution]
def train(data, m=8, k=64, iters=5):
    rng = np.random.default_rng(0)
    books = []
    for part in np.split(data, m, axis=1):
        c = part[rng.choice(len(part), k, replace=False)]
        for _ in range(iters):
            a = ((part[:, None] - c[None]) ** 2).sum(2).argmin(1)
            c = np.array([part[a == i].mean(0) if (a == i).any() else c[i] for i in range(k)])
        books.append(c)
    return books

def encode(data, books):
    parts = np.split(data, len(books), axis=1)
    return np.stack([((p[:, None] - c[None]) ** 2).sum(2).argmin(1) for p, c in zip(parts, books)], 1).astype(np.uint8)

def decode(codes, books):
    return np.hstack([c[codes[:, i]] for i, c in enumerate(books)])
# %% [check]
books = train(data)
codes = encode(data, books)
assert codes.shape == (2000, 8) and codes.dtype == np.uint8
assert data.nbytes / codes.nbytes == 32
err = ((decode(codes, books) - data) ** 2).mean() / data.var()
assert err < 0.5, f"reconstruction error {err:.2f}"
q = data[0] + 0.05
top = np.argsort(((decode(codes, books) - q) ** 2).sum(1))[:20]
assert 0 in top, "The true neighbour should survive compression"
