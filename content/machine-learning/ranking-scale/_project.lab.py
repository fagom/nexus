# %% [lab] 60 | Project: a ranking system in four stages
# %%
import numpy as np

rng = np.random.default_rng(0)
items = rng.normal(size=(2000, 8))
quality = rng.random(2000)
author = rng.integers(0, 100, 2000)
blocked = set(rng.choice(2000, 100, replace=False).tolist())
user = rng.normal(size=8)
len(items)
# %% [task] Retrieve
# Write `retrieve(user, k=200)`: the `k` item ids with the highest dot product, excluding `blocked`.
# %% [starter]
def retrieve(user, k=200):
    return list(range(k))
# %% [solution]
def retrieve(user, k=200):
    return [int(i) for i in np.argsort(-(items @ user)) if int(i) not in blocked][:k]
# %% [check]
ids = retrieve(user)
assert len(ids) == 200 and not set(ids) & blocked
assert (items[ids] @ user).min() >= max(items[i] @ user for i in range(2000) if i not in blocked and i not in set(ids))
# %% [task] Rank
# Write `rank(user, ids)` ordering by `sigmoid(dot) * (0.5 + quality)`, best first.
# %% [starter]
def rank(user, ids):
    return list(ids)
# %% [solution]
def rank(user, ids):
    ids = np.array(ids)
    s = 1 / (1 + np.exp(-(items[ids] @ user))) * (0.5 + quality[ids])
    return [int(i) for i in ids[np.argsort(-s)]]
# %% [check]
r = rank(user, retrieve(user))
s = lambda i: 1 / (1 + np.exp(-(items[i] @ user))) * (0.5 + quality[i])
assert sorted(r) == sorted(retrieve(user)) and all(s(a) >= s(b) for a, b in zip(r, r[1:]))
# %% [task] Re-rank and serve
# Write `serve(user, k=10)`: retrieve, rank, then keep at most one item per author.
# %% [starter]
def serve(user, k=10):
    return rank(user, retrieve(user))[:k]
# %% [solution]
def serve(user, k=10):
    out, authors = [], set()
    for i in rank(user, retrieve(user)):
        if author[i] not in authors:
            out.append(i)
            authors.add(author[i])
        if len(out) == k:
            break
    return out
# %% [check]
out = serve(user, 30)
assert len(out) == 30 and len({int(author[i]) for i in out}) == 30 and not set(out) & blocked
assert out[0] == rank(user, retrieve(user))[0]
