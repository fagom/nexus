# %% [lab] 25 | Arrays without loops
# %%
import numpy as np

a = np.arange(12).reshape(3, 4)
a, a.sum(axis=0), a.mean(axis=1)
# %%
view = a[0]
view[0] = 99
picked = a[[1, 2]]
picked[0, 0] = -1
a
# %% [task] Standardise columns
# Write `standardise(X)` so every column has mean 0 and standard deviation 1. A constant column should
# become all zeros, not `nan`. No Python loops.
# %% [starter]
def standardise(X):
    return X
# %% [hint]
# Replace a zero standard deviation with 1 using `np.where`.
# %% [solution]
def standardise(X):
    std = X.std(axis=0)
    return (X - X.mean(axis=0)) / np.where(std == 0, 1, std)
# %% [check]
X = np.array([[1.0, 5, 10], [2, 5, 20], [3, 5, 30]])
Z = standardise(X)
assert np.allclose(Z.mean(axis=0), 0) and np.allclose(Z.std(axis=0), [1, 0, 1]), Z
assert not np.isnan(Z).any(), "A constant column should not produce nan"
