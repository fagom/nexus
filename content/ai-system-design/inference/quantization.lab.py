# %% [lab] 30 | int8 quantisation
# %%
import numpy as np

rng = np.random.default_rng(0)
W = rng.normal(0, 0.1, (256, 256)).astype(np.float32)
W[0, 0] = 3.0                      # one outlier
x = rng.normal(size=256).astype(np.float32)
W.nbytes
# %% [task] Quantise per tensor and per row
# Write `quantize(W, axis=None)` returning `(q, scale)` with `q` int8 and `q * scale ≈ W` (symmetric,
# max absolute value maps to 127). `axis=1` gives one scale per row (keep dims).
# %% [starter]
def quantize(W, axis=None):
    return W.astype(np.int8), 1.0
# %% [solution]
def quantize(W, axis=None):
    scale = np.abs(W).max(axis=axis, keepdims=axis is not None) / 127
    return np.round(W / scale).astype(np.int8), scale
# %% [check]
q, s = quantize(W)
assert q.dtype == np.int8 and q.nbytes == W.nbytes // 4 and np.abs(q).max() == 127
assert np.abs(q * s - W).max() <= float(np.max(s)) / 2 + 1e-6
q2, s2 = quantize(W, axis=1)
assert s2.shape == (256, 1)
assert np.abs(q2[1:] * s2[1:] - W[1:]).mean() < np.abs(q[1:] * s - W[1:]).mean() / 3, "Per-row scales limit the damage an outlier does"
