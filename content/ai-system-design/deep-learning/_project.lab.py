# %% [lab] 50 | Project: a tiny language model
# Predict the next character with a model you train yourself.
# %%
import numpy as np

text = "the cat sat on the mat. the rat sat on the hat. " * 20
chars = sorted(set(text))
stoi = {c: i for i, c in enumerate(chars)}
ids = np.array([stoi[c] for c in text])
V = len(chars)
V, len(ids)
# %% [task] Make training examples
# Write `examples(ids, n)` returning `(X, y)`: every window of `n` ids and the id that follows it.
# %% [starter]
def examples(ids, n=3):
    return None, None
# %% [solution]
def examples(ids, n=3):
    X = np.stack([ids[i:i + n] for i in range(len(ids) - n)])
    return X, ids[n:]
# %% [check]
X, y = examples(ids, 3)
assert X.shape == (len(ids) - 3, 3) and y.shape == (len(ids) - 3,)
assert (X[1] == ids[1:4]).all() and y[0] == ids[3]
# %% [task] Train
# Write `train(X, y, steps, lr)`: one weight matrix `W` of shape `(n*V, V)` over one-hot context,
# softmax, cross-entropy, full-batch gradient descent. Return `(W, losses)`.
# %% [starter]
def onehot(X):
    return np.eye(V)[X].reshape(len(X), -1)

def train(X, y, steps=200, lr=1.0):
    return np.zeros((X.shape[1] * V, V)), []
# %% [solution]
def onehot(X):
    return np.eye(V)[X].reshape(len(X), -1)

def train(X, y, steps=200, lr=1.0):
    H, W, losses = onehot(X), np.zeros((X.shape[1] * V, V)), []
    for _ in range(steps):
        z = H @ W
        z -= z.max(1, keepdims=True)
        p = np.exp(z) / np.exp(z).sum(1, keepdims=True)
        losses.append(float(-np.log(p[np.arange(len(y)), y]).mean()))
        p[np.arange(len(y)), y] -= 1
        W -= lr * H.T @ p / len(y)
    return W, losses
# %% [check]
W, losses = train(*examples(ids, 3))
assert losses and abs(losses[0] - np.log(V)) < 1e-6, "An untrained model is uniform"
assert losses[-1] < 0.6, f"loss is still {losses[-1]:.2f}"
# %% [md]
# Train once on your examples, then use the weights.
# %%
W, losses = train(*examples(ids, 3))
round(losses[-1], 3) if losses else None
# %% [task] Generate
# Write `generate(W, prompt, length, n=3)` extending the prompt one most-likely character at a time.
# %% [starter]
def generate(W, prompt, length, n=3):
    return prompt
# %% [solution]
def generate(W, prompt, length, n=3):
    out = prompt
    for _ in range(length):
        x = np.array([[stoi[c] for c in out[-n:]]])
        out += chars[int((onehot(x) @ W).argmax())]
    return out
# %% [check]
g = generate(W, "the", 12)
assert g.startswith("the") and len(g) == 15, g
out = generate(W, "cat", 20)
assert all(out[i:i + 4] in text for i in range(len(out) - 3)), f"every 4 characters should be something seen in training: {out!r}"
