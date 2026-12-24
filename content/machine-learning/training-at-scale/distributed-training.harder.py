# %% [task] Harder: unequal shards
# Write `combine(grads, counts)`: average per-worker mean gradients weighted by their sample counts.
# Ignore workers with a count of 0, raise `ValueError` if none remain, and `FloatingPointError` if a used
# gradient is not finite.
# %% [starter]
import numpy as np

def combine(grads, counts):
    return np.mean(grads, axis=0)
# %% [solution]
import numpy as np

def combine(grads, counts):
    used = [(g, n) for g, n in zip(grads, counts) if n > 0]
    if not used:
        raise ValueError("no samples")
    if not all(np.isfinite(g).all() for g, _ in used):
        raise FloatingPointError("a worker sent a bad gradient")
    return sum(g * n for g, n in used) / sum(n for _, n in used)
# %% [check]
import numpy as np
out = combine([np.array([1.0]), np.array([5.0]), np.array([np.nan])], [3, 1, 0])
np.testing.assert_allclose(out, [2.0])
for bad, err in ((([np.array([1.0])], [0]), ValueError), (([np.array([np.inf])], [2]), FloatingPointError)):
    try:
        combine(*bad)
        raise AssertionError(err)
    except err:
        pass
