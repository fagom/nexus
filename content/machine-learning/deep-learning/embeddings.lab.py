# %% [lab] 30 | Meaning as vectors
# Build word vectors from co-occurrence counts, the idea behind embeddings.
# %%
import numpy as np

corpus = ["cat drinks milk", "dog drinks water", "cat chases mouse", "dog chases cat",
          "car needs fuel", "truck needs fuel", "car drives road", "truck drives road"]
vocab = sorted({w for s in corpus for w in s.split()})
index = {w: i for i, w in enumerate(vocab)}
len(vocab), vocab
# %% [task] Count, factorise, compare
# Write `vectors(dim)`: a co-occurrence matrix (words sharing a sentence), then the first `dim` columns of
# `U * S` from its SVD. Write `nearest(V, word)` returning the other word with the highest cosine similarity.
# %% [starter]
def vectors(dim=4):
    return np.random.default_rng(0).normal(size=(len(vocab), dim))

def nearest(V, word):
    return vocab[0]
# %% [solution]
def vectors(dim=4):
    C = np.zeros((len(vocab), len(vocab)))
    for s in corpus:
        ws = s.split()
        for a in ws:
            for b in ws:
                if a != b:
                    C[index[a], index[b]] += 1
    U, S, _ = np.linalg.svd(C)
    return U[:, :dim] * S[:dim]

def nearest(V, word):
    N = V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-9)
    sims = N @ N[index[word]]
    sims[index[word]] = -np.inf
    return vocab[int(sims.argmax())]
# %% [check]
V = vectors()
assert V.shape == (len(vocab), 4)
assert nearest(V, "car") == "truck", f"car's neighbour should be truck, got {nearest(V, 'car')}"
assert nearest(V, "truck") == "car"
