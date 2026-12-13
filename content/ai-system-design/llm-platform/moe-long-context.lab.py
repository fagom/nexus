# %% [lab] 40 | A mixture of experts router
# %%
import numpy as np

rng = np.random.default_rng(0)
tokens = rng.normal(size=(1000, 16))
gate = rng.normal(size=(16, 8))
gate[:, 0] *= 3                      # one expert is favoured
(tokens @ gate).shape
# %% [task] Route top-k and measure imbalance
# Write `route(tokens, gate, k=2)` returning an `(n, k)` array of expert ids with the highest gate scores,
# `load(ids, n_experts=8)` counting tokens per expert, and `imbalance(load)` = max over mean.
# %% [starter]
def route(tokens, gate, k=2):
    return np.zeros((len(tokens), k), int)

def load(ids, n_experts=8):
    return np.ones(n_experts)

def imbalance(load):
    return 1.0
# %% [solution]
def route(tokens, gate, k=2):
    return np.argsort(-(tokens @ gate), axis=1)[:, :k]

def load(ids, n_experts=8):
    return np.bincount(ids.ravel(), minlength=n_experts)

def imbalance(load):
    return float(load.max() / load.mean())
# %% [check]
ids = route(tokens, gate)
assert ids.shape == (1000, 2) and (ids[:, 0] != ids[:, 1]).all()
assert (ids[:, 0] == (tokens @ gate).argmax(1)).all()
l = load(ids)
assert l.sum() == 2000 and len(l) == 8
assert imbalance(l) > 1.3 and l.argmax() == 0, "The favoured expert is overloaded"
