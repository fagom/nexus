# %% [task] Harder: an honest interval
# Write `diff_interval(a, b, trials=2000, seed=0)`: paired pass lists. Bootstrap the difference in pass
# rate (b − a) by resampling cases with a seeded `numpy` generator and return the 2.5 and 97.5
# percentiles. Raise `ValueError` for different lengths or no cases.
# %% [starter]
def diff_interval(a, b, trials=2000, seed=0):
    d = sum(b) / len(b) - sum(a) / len(a)
    return d, d
# %% [solution]
import numpy as np

def diff_interval(a, b, trials=2000, seed=0):
    if len(a) != len(b) or not a:
        raise ValueError("need paired cases")
    d = np.array(b, dtype=float) - np.array(a, dtype=float)
    picks = np.random.default_rng(seed).integers(0, len(d), size=(trials, len(d)))
    lo, hi = np.percentile(d[picks].mean(axis=1), [2.5, 97.5])
    return float(lo), float(hi)
# %% [check]
a = [0] * 50 + [1] * 50
b = [1] * 10 + a[10:]
lo, hi = diff_interval(a, b)
assert 0 < lo < 0.1 < hi < 0.2, (lo, hi)
assert diff_interval(a, a) == (0, 0)
noisy = diff_interval([0, 1] * 10, [1, 0] * 10)
assert noisy[0] < 0 < noisy[1]
assert diff_interval(a, b) == (lo, hi), "reproducible"
try:
    diff_interval([], [])
    raise AssertionError("empty")
except ValueError:
    pass
