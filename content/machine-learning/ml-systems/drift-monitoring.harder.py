# %% [task] Harder: new categories and missing data
# Write `psi(reference, current)`: population stability index over categorical values, with `None` as its
# own category. Smooth zero shares with 1e-6. Raise `ValueError` if either side is empty.
# %% [starter]
import math
from collections import Counter

def psi(reference, current):
    r, c = Counter(reference), Counter(current)
    return sum((c[k] / len(current) - r[k] / len(reference)) * math.log((c[k] / len(current)) / (r[k] / len(reference))) for k in r)
# %% [solution]
import math
from collections import Counter

def psi(reference, current):
    if not reference or not current:
        raise ValueError("empty")
    r, c = Counter(reference), Counter(current)
    total = 0.0
    for k in set(r) | set(c):
        p, q = max(r[k] / len(reference), 1e-6), max(c[k] / len(current), 1e-6)
        total += (q - p) * math.log(q / p)
    return total
# %% [check]
base = ["a"] * 50 + ["b"] * 50
assert abs(psi(base, base)) < 1e-12
assert psi(base, ["a"] * 50 + ["new"] * 50) > 1, "a category never seen before"
assert psi(base, ["a"] * 100) > 1
assert psi(base, base[:90] + [None] * 10) > 0.2
try:
    psi(base, [])
    raise AssertionError("empty")
except ValueError:
    pass
