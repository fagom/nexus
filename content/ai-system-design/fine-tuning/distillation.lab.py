# %% [lab] 30 | Learn from soft labels
# %%
import numpy as np

rng = np.random.default_rng(0)
X = rng.normal(size=(600, 5))
teacher_w = rng.normal(size=(5, 3))

def softmax(z):
    e = np.exp(z - z.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)

softmax(X[:3] @ teacher_w).round(2)
# %% [task] Train the student
# Write `soft_targets(T)` (teacher probabilities at temperature `T`) and `distil(targets, T, steps, lr)`
# returning student weights `(5, 3)` that minimise cross-entropy between the student at temperature `T`
# and the targets.
# %% [starter]
def soft_targets(T=2.0):
    return softmax(X @ teacher_w)

def distil(targets, T=2.0, steps=500, lr=1.0):
    return np.zeros((5, 3))
# %% [solution]
def soft_targets(T=2.0):
    return softmax(X @ teacher_w / T)

def distil(targets, T=2.0, steps=500, lr=1.0):
    W = np.zeros((5, 3))
    for _ in range(steps):
        W -= lr * T * X.T @ (softmax(X @ W / T) - targets) / len(X)
    return W
# %% [check]
assert soft_targets(4.0).max(1).mean() < soft_targets(1.0).max(1).mean(), "A higher temperature softens"
W = distil(soft_targets(2.0))
assert ((X @ W).argmax(1) == (X @ teacher_w).argmax(1)).mean() > 0.97
