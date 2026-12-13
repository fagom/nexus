# %% [lab] 25 | Shapes and similarity
# %%
import numpy as np

col = np.array([[0], [10], [20]])
row = np.array([1, 2, 3, 4])
(col + row).shape, col + row
# %%
rng = np.random.default_rng(0)
docs, query = rng.normal(size=(5, 8)), rng.normal(size=8)
(docs @ query).round(2)
# %% [task] Top-k by cosine similarity
# Write `top_k(query, docs, k)` returning the **indexes** of the `k` most similar rows, best first.
# %% [starter]
def top_k(query, docs, k):
    return np.arange(k)
# %% [solution]
def top_k(query, docs, k):
    sims = (docs @ query) / (np.linalg.norm(docs, axis=1) * np.linalg.norm(query))
    return np.argsort(-sims)[:k]
# %% [check]
q = np.array([1.0, 0])
D = np.array([[0, 1.0], [5, 0], [1, 1], [-1, 0]])
assert list(top_k(q, D, 3)) == [1, 2, 0], f"got {list(top_k(q, D, 3))}; use cosine, not the raw dot product"
assert list(top_k(np.array([1.0, 1]), D, 1)) == [2]
