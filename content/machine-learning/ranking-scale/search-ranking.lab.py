# %% [lab] 45 | Learn to rank
# %%
import numpy as np

rng = np.random.default_rng(0)
true_w = np.array([2.0, 1.0, 0.0])                      # text match, freshness, noise
queries = [rng.random((8, 3)) for _ in range(200)]
labels = [np.digitize(q @ true_w + rng.normal(0, 0.1, 8), [1.0, 2.0]) for q in queries]
labels[:3]
# %% [task] NDCG and a pairwise ranker
# Write `ndcg(scores, labels, k=5)` with gain `2**label - 1` and discount `log2(position + 1)` (1.0 when all
# labels are 0), and `fit(queries, labels)` learning weights from pairs where one result has a higher label.
# %% [starter]
def ndcg(scores, labels, k=5):
    return 1.0

def fit(queries, labels, lr=0.1, epochs=30):
    return np.zeros(3)
# %% [solution]
def ndcg(scores, labels, k=5):
    def dcg(order):
        return sum((2 ** labels[i] - 1) / np.log2(p + 2) for p, i in enumerate(order[:k]))
    best = dcg(np.argsort(-labels))
    return float(dcg(np.argsort(-scores)) / best) if best else 1.0

def fit(queries, labels, lr=0.1, epochs=30):
    w = np.zeros(3)
    for _ in range(epochs):
        for x, y in zip(queries, labels):
            i, j = np.nonzero(y[:, None] > y[None, :])
            if len(i):
                d = x[i] - x[j]
                w += lr * ((1 / (1 + np.exp(d @ w)))[:, None] * d).mean(0)
    return w
# %% [check]
y = np.array([2, 0, 1])
assert ndcg(np.array([3.0, 1, 2]), y) == 1 and ndcg(np.array([1.0, 3, 2]), y) < 0.7
assert ndcg(np.array([1.0, 2]), np.array([0, 0])) == 1
w = fit(queries, labels)
mean = lambda wv: np.mean([ndcg(q @ wv, l) for q, l in zip(queries, labels)])
assert mean(w) > 0.95 and w[0] > w[1] > abs(w[2]), (mean(w), w.round(2))
