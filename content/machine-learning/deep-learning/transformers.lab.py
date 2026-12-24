# %% [lab] 35 | One transformer block
# %%
import numpy as np

rng = np.random.default_rng(0)
x = rng.normal(size=(6, 16))
W1, W2 = rng.normal(0, 0.1, (16, 64)), rng.normal(0, 0.1, (64, 16))

def self_attention(h):
    s = h @ h.T / 4
    s = np.where(np.triu(np.ones_like(s), 1) == 1, -1e9, s)
    w = np.exp(s - s.max(1, keepdims=True))
    return (w / w.sum(1, keepdims=True)) @ h
# %% [task] Assemble the block
# Write `layer_norm(x)` (zero mean and unit variance over the last axis) and `block(x)` using pre-norm
# residuals: `h = x + self_attention(layer_norm(x))`, then `h + mlp(layer_norm(h))`, where
# `mlp(z) = relu(z @ W1) @ W2`.
# %% [starter]
def layer_norm(x):
    return x

def block(x):
    return x
# %% [solution]
def layer_norm(x):
    return (x - x.mean(-1, keepdims=True)) / (x.std(-1, keepdims=True) + 1e-5)

def block(x):
    h = x + self_attention(layer_norm(x))
    return h + np.maximum(layer_norm(h) @ W1, 0) @ W2
# %% [check]
n = layer_norm(x)
assert np.allclose(n.mean(-1), 0, atol=1e-6) and np.allclose(n.std(-1), 1, atol=1e-3)
h = x + self_attention(layer_norm(x))
assert np.allclose(block(x), h + np.maximum(layer_norm(h) @ W1, 0) @ W2)
y = x.copy(); y[-1] += 5
assert np.allclose(block(x)[:-1], block(y)[:-1]), "Changing a later token must not change earlier outputs"
