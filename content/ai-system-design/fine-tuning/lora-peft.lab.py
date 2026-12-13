# %% [lab] 35 | Low-rank adapters
# %%
import numpy as np

rng = np.random.default_rng(0)
d = 64
W = rng.normal(0, 1, (d, d))                                   # frozen "pretrained" weights
delta = rng.normal(0, 1, (d, 2)) @ rng.normal(0, 1, (2, d))    # the change the task needs (rank 2)
X = rng.normal(0, 1, (500, d))
Y = X @ (W + delta)
np.linalg.matrix_rank(delta)
# %% [task] Train only A and B
# Write `train(r, steps, lr)` learning `A` (d×r) and `B` (r×d) so `X @ (W + A @ B)` matches `Y` by gradient
# descent, never changing `W`. Start `A` small and random and `B` at zero.
# %% [starter]
def train(r=2, steps=800, lr=0.01):
    return np.zeros((d, r)), np.zeros((r, d))
# %% [hint]
# `G = X.T @ (X @ (W + A @ B) - Y) / len(X)`, then `dA = G @ B.T`, `dB = A.T @ G`.
# %% [solution]
def train(r=2, steps=800, lr=0.01):
    A, B = np.random.default_rng(1).normal(0, 0.5, (d, r)), np.zeros((r, d))
    for _ in range(steps):
        G = X.T @ (X @ (W + A @ B) - Y) / len(X)
        A, B = A - lr * G @ B.T, B - lr * A.T @ G
    return A, B
# %% [check]
before = W.copy()
A, B = train()
assert A.shape == (64, 2) and B.shape == (2, 64) and np.array_equal(W, before), "Only the adapter trains"
err = np.mean((X @ (W + A @ B) - Y) ** 2) / np.mean((X @ W - Y) ** 2)
assert err < 0.05, f"The adapter removes only {1 - err:.0%} of the error"
assert A.size + B.size < W.size / 10
