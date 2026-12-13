# %% [lab] 40 | Build one feed request
# %%
import numpy as np

rng = np.random.default_rng(0)
N = 500
p_click, p_long, p_report = rng.random(N), rng.random(N), rng.random(N) * 0.2
creator = rng.integers(0, 40, N)
seen = set(range(0, 100))
N
# %% [task] Value score, filters and spacing
# Write `feed(k=10)`: drop seen items and those with `p_report > 0.15`; score
# `1*p_click + 3*p_long - 20*p_report`; return `k` ids, best first, **never two in a row from one creator**.
# %% [starter]
def feed(k=10):
    return list(range(k))
# %% [solution]
def feed(k=10):
    score = p_click + 3 * p_long - 20 * p_report
    pool = [int(i) for i in np.argsort(-score) if int(i) not in seen and p_report[i] <= 0.15]
    out = []
    while pool and len(out) < k:
        pick = next((i for i in pool if not out or creator[i] != creator[out[-1]]), None)
        if pick is None:
            break
        out.append(pick)
        pool.remove(pick)
    return out
# %% [check]
f = feed(20)
assert len(f) == 20 and len(set(f)) == 20 and not set(f) & seen
assert all(p_report[i] <= 0.15 for i in f)
assert all(creator[a] != creator[b] for a, b in zip(f, f[1:]))
s = p_click + 3 * p_long - 20 * p_report
assert f[0] == max((i for i in range(N) if i not in seen and p_report[i] <= 0.15), key=lambda i: s[i])
