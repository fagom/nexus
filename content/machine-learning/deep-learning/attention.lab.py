# %% [lab] 30 | Scaled dot-product attention
# %%
import numpy as np, matplotlib.pyplot as plt

rng = np.random.default_rng(0)
Q, K, V = rng.normal(size=(3, 5, 8))
Q.shape
# %% [task] Implement attention with a causal mask
# Write `attention(Q, K, V, causal=False)` returning `(output, weights)`. Scores are `Q @ K.T / sqrt(d)`,
# softmax per row. With `causal`, a token must not attend to later tokens.
# %% [starter]
def attention(Q, K, V, causal=False):
    n = len(Q)
    weights = np.full((n, n), 1 / n)
    return weights @ V, weights
# %% [hint]
# Set the upper triangle (`np.triu(..., k=1)`) to `-inf` before the softmax.
# %% [solution]
def attention(Q, K, V, causal=False):
    scores = Q @ K.T / np.sqrt(Q.shape[-1])
    if causal:
        scores = np.where(np.triu(np.ones_like(scores), k=1) == 1, -np.inf, scores)
    scores = scores - scores.max(axis=-1, keepdims=True)
    weights = np.exp(scores) / np.exp(scores).sum(axis=-1, keepdims=True)
    return weights @ V, weights
# %% [check]
out, w = attention(Q, K, V)
assert np.allclose(w.sum(1), 1) and out.shape == (5, 8)
e = np.exp(Q @ K.T / np.sqrt(8))
assert np.allclose(w, e / e.sum(1, keepdims=True)), "Scale by sqrt(d), then softmax each row"
_, c = attention(Q, K, V, causal=True)
assert np.allclose(np.triu(c, 1), 0) and np.allclose(c.sum(1), 1), "No attention to the future"
assert not np.isnan(attention(Q * 1000, K, V)[1]).any(), "Keep the softmax numerically stable"
# %% [md]
# Look at who attends to whom.
# %%
plt.imshow(attention(Q, K, V, causal=True)[1]); plt.colorbar(); plt.xlabel("attended to"); plt.ylabel("token"); plt.show()
