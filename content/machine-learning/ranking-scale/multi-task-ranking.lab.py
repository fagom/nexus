# %% [lab] 40 | Combine predictions into value
# %%
import numpy as np

rng = np.random.default_rng(0)
position = rng.integers(1, 11, 20000)
quality = rng.random(20000)
click = rng.random(20000) < quality * (1 / position**0.7)
click.mean()
# %% [task] Remove position bias
# Some traffic showed items in random order. Write `position_bias(position, click)` returning the click rate
# at each position 1..10 divided by position 1's, and `debiased(position, click, bias)`: clicks weighted by
# `1 / bias` averaged, per item.
# %% [starter]
def position_bias(position, click):
    return np.ones(10)

def debiased(position, click, bias):
    return float(click.mean())
# %% [solution]
def position_bias(position, click):
    rate = np.array([click[position == p].mean() for p in range(1, 11)])
    return rate / rate[0]

def debiased(position, click, bias):
    return float(np.mean(click / bias[position - 1]))
# %% [check]
bias = position_bias(position, click)
assert len(bias) == 10 and bias[0] == 1 and bias[9] < 0.3
assert np.allclose(bias, 1 / np.arange(1, 11) ** 0.7, atol=0.06), bias.round(2)
low = position >= 6
assert click[low].mean() < 0.15
assert abs(debiased(position[low], click[low], bias) - quality[low].mean()) < 0.05, "Weighted clicks should recover quality"
