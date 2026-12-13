# %% [lab] 40 | Is B really better?
# %%
import numpy as np

rng = np.random.default_rng(0)
a = (rng.random(200) < 0.70).astype(float)
b = np.clip(a + (rng.random(200) < 0.12) - (rng.random(200) < 0.04), 0, 1)
a.mean(), b.mean()
# %% [task] Paired bootstrap
# Write `bootstrap(a, b, n=2000, seed=0)` returning the 2.5th and 97.5th percentiles of the mean of `b - a`
# over resamples of **cases**, and `verdict(a, b)`: `"better"`, `"worse"` or `"unclear"`.
# %% [starter]
def bootstrap(a, b, n=2000, seed=0):
    return 0.0, 0.0

def verdict(a, b):
    return "better" if b.mean() > a.mean() else "worse"
# %% [solution]
def bootstrap(a, b, n=2000, seed=0):
    d = b - a
    idx = np.random.default_rng(seed).integers(0, len(d), (n, len(d)))
    lo, hi = np.percentile(d[idx].mean(1), [2.5, 97.5])
    return float(lo), float(hi)

def verdict(a, b):
    lo, hi = bootstrap(a, b)
    return "better" if lo > 0 else "worse" if hi < 0 else "unclear"
# %% [check]
lo, hi = bootstrap(a, b)
assert lo < (b - a).mean() < hi and lo > 0
assert verdict(a, b) == "better" and verdict(b, a) == "worse"
small = np.array([0, 1, 0, 1, 1.0])
assert verdict(small, np.array([1, 1, 0, 1, 0.0])) == "unclear", "Five cases prove nothing"
