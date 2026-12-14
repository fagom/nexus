# %% [task] Harder: merge without corrupting the base
# Write `merge(base, adapter)`: `adapter` is `{"A", "B", "alpha", "base_id"}` and `base` is
# `{"weight", "id"}`. Return `weight + B @ A * alpha / rank` as a new array. Raise `ValueError` for another
# base id or incompatible shapes.
# %% [starter]
def merge(base, adapter):
    base["weight"] += adapter["B"] @ adapter["A"]
    return base["weight"]
# %% [solution]
def merge(base, adapter):
    w, a, b = base["weight"], adapter["A"], adapter["B"]
    if adapter["base_id"] != base["id"] or b.shape[0] != w.shape[0] or a.shape[1] != w.shape[1] or a.shape[0] != b.shape[1]:
        raise ValueError("adapter does not fit this model")
    return w + (b @ a) * (adapter["alpha"] / a.shape[0])
# %% [check]
import numpy as np
base = {"weight": np.ones((3, 4)), "id": "m1"}
ad = {"A": np.ones((2, 4)), "B": np.ones((3, 2)), "alpha": 4, "base_id": "m1"}
out = merge(base, ad)
assert (out == 5).all() and (base["weight"] == 1).all(), "do not change the base"
for bad in ({**ad, "base_id": "m2"}, {**ad, "A": np.ones((2, 5))}):
    try:
        merge(base, bad)
        raise AssertionError("must refuse")
    except ValueError:
        pass
