# %% [task] Harder: the edge cases of sampling
# Write `distribution(logits, temperature, top_p)`: the final probabilities. Temperature 0 puts all weight
# on the largest logit; otherwise apply softmax stably, keep the smallest set of top tokens whose mass
# reaches `top_p`, and renormalise. Reject negative temperature with `ValueError`.
# %% [starter]
import numpy as np

def distribution(logits, temperature, top_p):
    p = np.exp(logits / temperature)
    return p / p.sum()
# %% [solution]
import numpy as np

def distribution(logits, temperature, top_p):
    if temperature < 0:
        raise ValueError("temperature")
    logits = np.asarray(logits, dtype=float)
    if temperature == 0:
        out = np.zeros_like(logits)
        out[logits.argmax()] = 1
        return out
    z = (logits - logits.max()) / temperature
    p = np.exp(z) / np.exp(z).sum()
    order = np.argsort(-p, kind="stable")
    keep = order[: np.searchsorted(np.cumsum(p[order]), top_p - 1e-12) + 1]
    out = np.zeros_like(p)
    out[keep] = p[keep]
    return out / out.sum()
# %% [check]
import numpy as np
np.testing.assert_array_equal(distribution([1, 3, 2], 0, 0.9), [0, 1, 0])
big = distribution([5000, 4999], 1, 1.0)
assert np.isfinite(big).all() and abs(big.sum() - 1) < 1e-9
np.testing.assert_allclose(distribution(np.log([0.5, 0.3, 0.2]), 1, 0.8), [0.625, 0.375, 0])
np.testing.assert_allclose(distribution(np.log([0.5, 0.3, 0.2]), 1, 0.1), [1, 0, 0])
try:
    distribution([1], -1, 1)
    raise AssertionError("negative")
except ValueError:
    pass
