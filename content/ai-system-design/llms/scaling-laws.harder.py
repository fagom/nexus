# %% [task] Harder: refuse to extrapolate too far
# Write `predict(sizes, losses, target, max_factor=10)`: fit `loss = a * size^b` in log space and predict
# for `target`. Raise `ValueError` with fewer than three points, any non-positive value, or a target more
# than `max_factor` times the largest size measured.
# %% [starter]
import numpy as np

def predict(sizes, losses, target, max_factor=10):
    b, a = np.polyfit(np.log(sizes), np.log(losses), 1)
    return float(np.exp(a) * target**b)
# %% [solution]
import numpy as np

def predict(sizes, losses, target, max_factor=10):
    if len(sizes) < 3 or len(sizes) != len(losses) or min(*sizes, *losses, target) <= 0:
        raise ValueError("not enough data")
    if target > max_factor * max(sizes):
        raise ValueError("too far beyond the measurements")
    b, a = np.polyfit(np.log(sizes), np.log(losses), 1)
    return float(np.exp(a) * target**b)
# %% [check]
sizes = [1, 10, 100]
assert abs(predict(sizes, [8, 4, 2], 1000) - 1) < 1e-6
for bad in (([1, 2], [2, 1], 3), (sizes, [8, 4, 2], 1001), (sizes, [8, 0, 2], 10), (sizes, [8, 4, 2], -1)):
    try:
        predict(*bad)
        raise AssertionError(bad)
    except ValueError:
        pass
