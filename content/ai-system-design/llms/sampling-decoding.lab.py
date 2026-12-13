# %% [lab] 30 | Temperature, top-k and top-p
# %%
import numpy as np

tokens = ["the", "a", "cat", "dog", "banana", "zebra"]
logits = np.array([4.0, 3.5, 2.0, 1.8, -1.0, -3.0])

def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()

dict(zip(tokens, softmax(logits).round(3)))
# %% [task] Build the sampler
# Write `distribution(logits, temperature=1.0, top_k=None, top_p=None)` returning the probabilities after:
# temperature (0 means greedy), then top-k, then top-p (keep the smallest set of most likely tokens whose
# total reaches `top_p`), renormalised.
# %% [starter]
def distribution(logits, temperature=1.0, top_k=None, top_p=None):
    return softmax(logits)
# %% [solution]
def distribution(logits, temperature=1.0, top_k=None, top_p=None):
    if temperature == 0:
        return np.eye(len(logits))[int(logits.argmax())]
    p = softmax(logits / temperature)
    order = np.argsort(-p)
    keep = order if top_k is None else order[:top_k]
    if top_p is not None:
        total = np.cumsum(p[keep] / p[keep].sum())
        keep = keep[: int(np.searchsorted(total, top_p)) + 1]
    out = np.zeros_like(p)
    out[keep] = p[keep]
    return out / out.sum()
# %% [check]
assert distribution(logits, 0).tolist() == [1, 0, 0, 0, 0, 0]
assert distribution(logits, 2.0)[0] < distribution(logits, 1.0)[0] < distribution(logits, 0.5)[0]
k = distribution(logits, top_k=2)
assert (k > 0).sum() == 2 and abs(k.sum() - 1) < 1e-9
assert (distribution(logits, top_p=0.5) > 0).sum() == 1 and (distribution(logits, top_p=0.9) > 0).sum() == 3
