# %% [lab] 45 | Train two towers
# %%
import numpy as np

rng = np.random.default_rng(0)
U_true, I_true = rng.normal(size=(200, 4)), rng.normal(size=(300, 4))
pairs = [(u, int(i)) for u in range(200) for i in np.argsort(-(I_true @ U_true[u]))[:5]]
len(pairs)
# %% [task] In-batch negatives
# Write `train(steps=600, lr=0.5, dim=8, batch=64)` returning user and item embedding tables `(U, I)`: for a
# random batch of pairs, treat the other items in the batch as negatives (softmax over `U[u] @ I[items].T`,
# target on the diagonal). Write `recall_at(U, I, k=20)` over `pairs`.
# %% [starter]
def train(steps=600, lr=0.5, dim=8, batch=64):
    return np.zeros((200, dim)), np.zeros((300, dim))

def recall_at(U, I, k=20):
    return 0.0
# %% [solution]
def train(steps=600, lr=0.5, dim=8, batch=64):
    r = np.random.default_rng(1)
    U, I = r.normal(0, 0.1, (200, dim)), r.normal(0, 0.1, (300, dim))
    data = np.array(pairs)
    for _ in range(steps):
        u, i = data[r.integers(0, len(data), batch)].T
        z = U[u] @ I[i].T
        z -= z.max(1, keepdims=True)
        p = np.exp(z) / np.exp(z).sum(1, keepdims=True)
        p -= np.eye(batch)
        du, di = p @ I[i], p.T @ U[u]
        np.add.at(U, u, -lr * du / 8)
        np.add.at(I, i, -lr * di / 8)
    return U, I

def recall_at(U, I, k=20):
    top = np.argsort(-(U @ I.T), axis=1)[:, :k]
    return float(np.mean([i in top[u] for u, i in pairs]))
# %% [check]
U, I = train()
r = recall_at(U, I)
assert r > 0.6, f"recall@20 is {r:.2f}; chance is about 0.07"
assert abs(recall_at(U, I, 300) - 1) < 1e-9
