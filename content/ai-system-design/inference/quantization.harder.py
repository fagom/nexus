# %% [task] Harder: one outlier ruins the scale
# Write `quantise(x, percentile=99.0)`: symmetric int8 with the scale taken from that percentile of
# absolute values, values beyond it clipped. Return `(q, scale)`. An all-zero input must give zeros and
# scale 1.
# %% [starter]
import numpy as np

def quantise(x, percentile=99.0):
    scale = np.abs(x).max() / 127
    return np.round(x / scale).astype(np.int8), scale
# %% [solution]
import numpy as np

def quantise(x, percentile=99.0):
    top = np.percentile(np.abs(x), percentile)
    scale = top / 127 if top > 0 else 1.0
    return np.clip(np.round(x / scale), -127, 127).astype(np.int8), float(scale)
# %% [check]
import numpy as np
x = np.random.default_rng(0).normal(size=10_000)
x[0] = 10_000.0
q, s = quantise(x)
assert q.dtype == np.int8 and q[0] == 127
assert np.abs(q[1:] * s - x[1:]).mean() < 0.02, "the outlier must not set the scale"
q, s = quantise(np.zeros(4))
assert (q == 0).all() and s == 1.0
