# %% [task] Harder: a loss that never becomes NaN
# Write `cross_entropy(logits, targets)`: mean loss for `(n, classes)` logits and integer targets, stable
# for very large values. Raise `ValueError` for a target out of range or an empty batch.
# %% [starter]
import numpy as np

def cross_entropy(logits, targets):
    p = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
    return -np.log(p[np.arange(len(targets)), targets]).mean()
# %% [solution]
import numpy as np

def cross_entropy(logits, targets):
    t = np.asarray(targets)
    if len(t) == 0 or t.min() < 0 or t.max() >= logits.shape[1]:
        raise ValueError("bad targets")
    top = logits.max(axis=1, keepdims=True)
    log_sum = top[:, 0] + np.log(np.exp(logits - top).sum(axis=1))
    return float((log_sum - logits[np.arange(len(t)), t]).mean())
# %% [check]
import numpy as np
assert abs(cross_entropy(np.zeros((2, 4)), [0, 3]) - np.log(4)) < 1e-9
assert abs(cross_entropy(np.array([[1000.0, 0.0]]), [1]) - 1000) < 1e-6
for bad in ([2], [-1], []):
    try:
        cross_entropy(np.zeros((len(bad), 2)), bad)
        raise AssertionError(bad)
    except ValueError:
        pass
