# %% [lab] 25 | Fit a power law and extrapolate
# This is a simulation with made-up measurements.
# %%
import numpy as np

rng = np.random.default_rng(0)
compute = np.array([1e18, 1e19, 1e20, 1e21, 1e22])
loss = 1.8 + 40 * (compute / 1e18) ** -0.3 * np.exp(rng.normal(0, 0.02, 5))
for c, l in zip(compute, loss):
    print(f"{c:.0e}  {l:.2f}")
# %% [task] Recover the exponent
# The model is `loss = floor + a * (compute / 1e18) ** -b` with `floor = 1.8`. Write `fit(compute, loss)`
# returning `(a, b)` with a straight-line fit in log space, and `compute_for(target, a, b)`.
# %% [starter]
def fit(compute, loss, floor=1.8):
    return 1.0, 0.0

def compute_for(target, a, b, floor=1.8):
    return 1e18
# %% [solution]
def fit(compute, loss, floor=1.8):
    slope, intercept = np.polyfit(np.log(compute / 1e18), np.log(loss - floor), 1)
    return float(np.exp(intercept)), float(-slope)

def compute_for(target, a, b, floor=1.8):
    return float(1e18 * ((target - floor) / a) ** (-1 / b))
# %% [check]
a, b = fit(compute, loss)
assert abs(b - 0.3) < 0.02 and 35 < a < 45, (a, b)
c = compute_for(2.0, a, b)
assert abs(1.8 + a * (c / 1e18) ** -b - 2.0) < 1e-6
assert compute_for(1.9, a, b) > 5 * c, "Each further step costs much more"
