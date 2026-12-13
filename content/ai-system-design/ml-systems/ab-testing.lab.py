# %% [lab] 35 | Is the difference real?
# %%
import numpy as np
from statistics import NormalDist

rng = np.random.default_rng(0)
control, variant = rng.random(5000) < 0.10, rng.random(5000) < 0.115
control.mean(), variant.mean()
# %% [task] A two-proportion test and a sample size
# Write `p_value(conv_a, n_a, conv_b, n_b)` (two-sided z-test with the pooled rate) and
# `sample_size(p, lift, alpha=0.05, power=0.8)` per group:
# `n = (z_{1-α/2} + z_{power})² · (p(1-p) + q(1-q)) / (q - p)²` with `q = p + lift`, rounded up.
# %% [starter]
def p_value(conv_a, n_a, conv_b, n_b):
    return 1.0

def sample_size(p, lift, alpha=0.05, power=0.8):
    return 100
# %% [solution]
import math

def p_value(conv_a, n_a, conv_b, n_b):
    pool = (conv_a + conv_b) / (n_a + n_b)
    se = math.sqrt(pool * (1 - pool) * (1 / n_a + 1 / n_b))
    return 2 * (1 - NormalDist().cdf(abs(conv_b / n_b - conv_a / n_a) / se))

def sample_size(p, lift, alpha=0.05, power=0.8):
    z = NormalDist().inv_cdf
    q = p + lift
    return math.ceil((z(1 - alpha / 2) + z(power)) ** 2 * (p * (1 - p) + q * (1 - q)) / lift**2)
# %% [check]
assert abs(p_value(100, 1000, 100, 1000) - 1) < 1e-9
assert p_value(100, 1000, 150, 1000) < 0.001 and 0.05 < p_value(100, 1000, 120, 1000) < 0.2
n = sample_size(0.10, 0.01)
assert 14000 < n < 15500, n
assert sample_size(0.10, 0.005) > 3.5 * n, "Half the effect needs about four times the users"
