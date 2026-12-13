# %% [lab] 40 | Hashing and calibration
# %%
import numpy as np
import hashlib

def bucket(feature, size=1024):
    return int.from_bytes(hashlib.md5(feature.encode()).digest()[:4], "big") % size

bucket("country=in"), bucket("ad=881")
# %% [task] Correct for downsampled negatives
# Training kept every click but only a fraction `w` of non-clicks, so predictions are too high. Write
# `recalibrate(p, w) = p / (p + (1 - p) / w)`, `ecpm(bid_per_click, p)` = expected value per 1000
# impressions, and `auction(ads, w)` returning the name of the winning ad from `{name: (bid, p)}`.
# %% [starter]
def recalibrate(p, w):
    return p

def ecpm(bid_per_click, p):
    return bid_per_click

def auction(ads, w):
    return next(iter(ads))
# %% [solution]
def recalibrate(p, w):
    return p / (p + (1 - p) / w)

def ecpm(bid_per_click, p):
    return 1000 * bid_per_click * p

def auction(ads, w):
    return max(ads, key=lambda n: ecpm(ads[n][0], recalibrate(ads[n][1], w)))
# %% [check]
rng = np.random.default_rng(0)
clicks = rng.random(200_000) < 0.02
keep = clicks | (rng.random(200_000) < 0.1)
trained = clicks[keep].mean()
assert abs(recalibrate(trained, 0.1) - 0.02) < 0.002, recalibrate(trained, 0.1)
assert recalibrate(0.3, 1.0) == 0.3
assert abs(ecpm(2.0, 0.01) - 20) < 1e-9
assert auction({"a": (10.0, 0.01), "b": (1.0, 0.2)}, 1.0) == "b"
