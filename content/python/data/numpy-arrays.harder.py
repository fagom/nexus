# %% [task] Harder: scale without NaN
# Write `standardise(x)` for a 2-D float array: each column to mean 0 and deviation 1. A constant column
# becomes zeros, `NaN`s are ignored in the statistics and stay `NaN`, and `x` must not change.
# %% [starter]
import numpy as np

def standardise(x):
    return (x - x.mean(axis=0)) / x.std(axis=0)
# %% [solution]
import numpy as np

def standardise(x):
    mean = np.nanmean(x, axis=0)
    std = np.nanstd(x, axis=0)
    return (x - mean) / np.where(std == 0, 1.0, std)
# %% [check]
import numpy as np
x = np.array([[1.0, 7.0], [3.0, 7.0], [np.nan, 7.0]])
before = x.copy()
out = standardise(x)
np.testing.assert_allclose(out[:2], [[-1, 0], [1, 0]])
assert np.isnan(out[2, 0]) and out[2, 1] == 0
np.testing.assert_array_equal(x, before)
