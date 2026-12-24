# %% [lab] 40 | Assignment and variance reduction
# %%
import numpy as np

rng = np.random.default_rng(0)
pre = rng.gamma(2, 10, 20000)                      # each user's spend before the experiment
treated = rng.random(20000) < 0.5
post = pre * 0.8 + rng.normal(0, 5, 20000) + treated * 0.5
post[treated].mean() - post[~treated].mean()
# %% [task] Hash assignment and CUPED
# Write `assign(user_id, experiment, share=0.5)` returning `"treatment"` or `"control"` deterministically
# from a hash of both. Write `cuped(post, pre)` = `post - θ (pre - mean(pre))` with `θ = cov / var`.
# %% [starter]
def assign(user_id, experiment, share=0.5):
    return "control"

def cuped(post, pre):
    return post
# %% [solution]
import hashlib

def assign(user_id, experiment, share=0.5):
    h = hashlib.sha256(f"{experiment}:{user_id}".encode()).digest()
    return "treatment" if int.from_bytes(h[:4], "big") / 2**32 < share else "control"

def cuped(post, pre):
    theta = np.cov(post, pre)[0, 1] / np.var(pre, ddof=1)
    return post - theta * (pre - pre.mean())
# %% [check]
groups = [assign(i, "x") for i in range(20000)]
assert groups == [assign(i, "x") for i in range(20000)] and 0.48 < groups.count("treatment") / 20000 < 0.52
other = [assign(i, "y") for i in range(20000)]
both = sum(a == b == "treatment" for a, b in zip(groups, other)) / 20000
assert 0.23 < both < 0.27, "Two experiments must split users independently"
adj = cuped(post, pre)
assert abs(adj.mean() - post.mean()) < 1e-9 and adj.var() < post.var() / 5
assert abs((adj[treated].mean() - adj[~treated].mean()) - 0.5) < 0.2
