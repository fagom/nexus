# %% [lab] 35 | A neural network in NumPy
# XOR cannot be separated by a line. A hidden layer fixes that.
# %%
import numpy as np

X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], float)
y = np.array([[0], [1], [1], [0]], float)
sigmoid = lambda z: 1 / (1 + np.exp(-z))
rng = np.random.default_rng(0)
W1, b1 = rng.normal(0, 1, (2, 8)), np.zeros(8)
W2, b2 = rng.normal(0, 1, (8, 1)), np.zeros(1)
# %% [task] Forward and backward
# Write `forward(X)` returning `(hidden, out)` using `tanh` then `sigmoid`, and `train(steps, lr)` that
# updates the global weights by backpropagation with mean squared error.
# %% [starter]
def forward(X):
    return np.zeros((len(X), 8)), np.zeros((len(X), 1))

def train(steps=3000, lr=0.5):
    pass

train()
forward(X)[1].round(2)
# %% [hint]
# `d_out = (out - y) * out * (1 - out)`; `d_hidden = d_out @ W2.T * (1 - hidden**2)`.
# %% [solution]
def forward(X):
    hidden = np.tanh(X @ W1 + b1)
    return hidden, sigmoid(hidden @ W2 + b2)

def train(steps=3000, lr=0.5):
    global W1, b1, W2, b2
    for _ in range(steps):
        hidden, out = forward(X)
        d_out = (out - y) * out * (1 - out)
        d_hidden = d_out @ W2.T * (1 - hidden**2)
        W2 -= lr * hidden.T @ d_out
        b2 -= lr * d_out.sum(0)
        W1 -= lr * X.T @ d_hidden
        b1 -= lr * d_hidden.sum(0)

train()
forward(X)[1].round(2)
# %% [check]
h, out = forward(X)
assert h.shape == (4, 8) and out.shape == (4, 1)
assert np.allclose((out > 0.5).astype(float), y) and np.mean((out - y) ** 2) < 0.02, f"XOR not learned: {out.ravel().round(2)}"
