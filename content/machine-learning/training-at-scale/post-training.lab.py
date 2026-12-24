# %% [lab] 30 | A reward model from preferences
# Learn what people prefer from pairs, the signal behind preference tuning.
# %%
import numpy as np

rng = np.random.default_rng(0)
true_w = np.array([2.0, -1.0, 0.5])          # helpful, verbose, polite (hidden from the model)
A, B = rng.normal(size=(2, 500, 3))
prefer_a = ((A - B) @ true_w + rng.normal(0, 0.3, 500) > 0).astype(float)
prefer_a.mean()
# %% [task] Fit the Bradley-Terry loss
# Write `fit(A, B, prefer_a)` returning weights `w` so that `sigmoid((A - B) @ w)` predicts the preference.
# Use gradient descent.
# %% [starter]
def fit(A, B, prefer_a, lr=0.5, steps=300):
    return np.zeros(3)
# %% [solution]
def fit(A, B, prefer_a, lr=0.5, steps=300):
    D, w = A - B, np.zeros(A.shape[1])
    for _ in range(steps):
        p = 1 / (1 + np.exp(-D @ w))
        w -= lr * D.T @ (p - prefer_a) / len(D)
    return w
# %% [check]
w = fit(A, B, prefer_a)
acc = (((A - B) @ w > 0) == prefer_a).mean()
assert acc > 0.9, f"accuracy {acc:.2f}"
assert w[0] > 0 > w[1], "It should learn that helpful is good and verbose is bad"
