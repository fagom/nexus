# %% [lab] 35 | Candidates, then ranking
# %%
import numpy as np

rng = np.random.default_rng(0)
items = rng.normal(size=(1000, 8))
popularity = rng.random(1000)
user = rng.normal(size=8)
items.shape
# %% [task] Two stages and a diversity rule
# Write `candidates(user, n=100)`: ids with the highest dot product. Write `rank(user, ids, k=5)`: score
# `dot + 2 * popularity`, but take at most 2 items from each category (`id % 10`).
# %% [starter]
def candidates(user, n=100):
    return np.arange(n)

def rank(user, ids, k=5):
    return list(ids[:k])
# %% [solution]
def candidates(user, n=100):
    return np.argsort(-(items @ user))[:n]

def rank(user, ids, k=5):
    scores = items[ids] @ user + 2 * popularity[ids]
    out, used = [], {}
    for i in ids[np.argsort(-scores)]:
        c = int(i) % 10
        if used.get(c, 0) < 2:
            out.append(int(i)); used[c] = used.get(c, 0) + 1
        if len(out) == k:
            break
    return out
# %% [check]
c = candidates(user, 100)
assert set(c) == set(np.argsort(-(items @ user))[:100])
top = rank(user, c, 8)
assert len(top) == 8 and set(top) <= set(c)
assert max(sum(i % 10 == d for i in top) for d in range(10)) <= 2
s = lambda i: items[i] @ user + 2 * popularity[i]
assert s(top[0]) == max(s(i) for i in c)
