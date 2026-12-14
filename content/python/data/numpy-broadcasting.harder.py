# %% [task] Harder: nearest point without blowing memory
# Write `nearest(points, centres, block=1000)`: the index of the closest centre for every point, working
# through at most `block` points at a time. Reject arrays whose column counts differ with `ValueError`.
# %% [starter]
import numpy as np

def nearest(points, centres, block=1000):
    d = ((points[:, None, :] - centres[None, :, :]) ** 2).sum(axis=2)
    return d.argmin(axis=1)
# %% [solution]
import numpy as np

def nearest(points, centres, block=1000):
    if points.ndim != 2 or centres.ndim != 2 or points.shape[1] != centres.shape[1]:
        raise ValueError("shapes do not match")
    out = np.empty(len(points), dtype=int)
    for i in range(0, len(points), block):
        d = ((points[i:i + block, None, :] - centres[None, :, :]) ** 2).sum(axis=2)
        out[i:i + block] = d.argmin(axis=1)
    return out
# %% [check]
import numpy as np
import tracemalloc
rng = np.random.default_rng(0)
p, c = rng.random((200_000, 4)), rng.random((100, 4))
tracemalloc.start()
got = nearest(p, c)
peak = tracemalloc.get_traced_memory()[1]
tracemalloc.stop()
assert peak < 60_000_000, f"used {peak // 1_000_000} MB"
np.testing.assert_array_equal(got[:500], ((p[:500, None] - c[None]) ** 2).sum(2).argmin(1))
try:
    nearest(p[:2], c[:, :1])
    raise AssertionError("mismatched columns must be rejected")
except ValueError:
    pass
