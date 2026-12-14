# %% [task] Harder: mismatched and zero vectors
# Write `neighbours(query, index, k)`: `index` holds `{"id", "vector", "model"}` and `query` is
# `{"vector", "model"}`. Return ids by cosine similarity, best first. Raise `ValueError` for a different
# model or dimension; skip zero vectors.
# %% [starter]
import numpy as np

def neighbours(query, index, k):
    q = np.array(query["vector"])
    return [r["id"] for r in sorted(index, key=lambda r: -float(q @ np.array(r["vector"])))][:k]
# %% [solution]
import numpy as np

def neighbours(query, index, k):
    q = np.array(query["vector"], dtype=float)
    scored = []
    for r in index:
        v = np.array(r["vector"], dtype=float)
        if r["model"] != query["model"] or v.shape != q.shape:
            raise ValueError("vectors from different models")
        norm = np.linalg.norm(q) * np.linalg.norm(v)
        if norm:
            scored.append((-(q @ v) / norm, r["id"]))
    return [i for _, i in sorted(scored)[:k]]
# %% [check]
q = {"vector": [1, 0], "model": "m1"}
idx = [{"id": "long", "vector": [5, 5], "model": "m1"}, {"id": "near", "vector": [1, 0.1], "model": "m1"},
       {"id": "zero", "vector": [0, 0], "model": "m1"}]
assert neighbours(q, idx, 5) == ["near", "long"]
for bad in ({"id": "x", "vector": [1, 0], "model": "m2"}, {"id": "y", "vector": [1], "model": "m1"}):
    try:
        neighbours(q, idx + [bad], 1)
        raise AssertionError(bad)
    except ValueError:
        pass
