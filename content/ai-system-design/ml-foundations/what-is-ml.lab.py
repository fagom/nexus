# %% [lab] 20 | Rules versus learning
# Solve the same problem by hand-written rule and by fitting examples.
# %%
import numpy as np

rng = np.random.default_rng(0)
links = rng.integers(0, 10, 400)
spam = (links + rng.normal(0, 1.5, 400) > 5).astype(int)
train_x, test_x, train_y, test_y = links[:300], links[300:], spam[:300], spam[300:]
((test_x > 8).astype(int) == test_y).mean()
# %% [task] Learn the threshold
# Write `fit(x, y)` returning the integer threshold `t` in 0..10 for which predicting `x > t` is most
# accurate on the examples given.
# %% [starter]
def fit(x, y):
    return 8
# %% [solution]
def fit(x, y):
    return max(range(11), key=lambda t: ((x > t).astype(int) == y).mean())
# %% [check]
t = fit(train_x, train_y)
assert ((test_x > t).astype(int) == test_y).mean() > 0.8, f"threshold {t} does not generalise well"
assert fit(np.array([1, 2, 7, 8]), np.array([0, 0, 1, 1])) in range(2, 7)
