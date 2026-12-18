# %% [task] Harder: Does the judge agree with people
# Write `cohens_kappa(a, b)` for two equal-length lists of labels (human labels and judge labels). Observed agreement `po` is the share of positions where they match. Expected agreement `pe`
# is the sum over every label of (its share in `a`) times (its share in `b`). The result is `(po - pe) / (1 - pe)` rounded to 3 decimals; when `pe` is 1 return 1.0 if `po` is 1 else 0.0. Raise `ValueError` for lists of different or zero length.
# %% [starter]
def cohens_kappa(a, b):
    return 0.0
# %% [hint]
# `Counter(a)[label] / n` gives a label's share.
# %% [solution]
from collections import Counter

def cohens_kappa(a, b):
    if len(a) != len(b) or not a:
        raise ValueError("need two lists of the same non-zero length")
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum((ca[l] / n) * (cb[l] / n) for l in set(ca) | set(cb))
    if pe == 1:
        return 1.0 if po == 1 else 0.0
    return round((po - pe) / (1 - pe), 3)
# %% [check]
assert cohens_kappa(["pass", "pass", "fail", "fail"], ["pass", "pass", "fail", "fail"]) == 1.0
assert cohens_kappa(["p", "p", "p", "f"], ["p", "p", "f", "f"]) == 0.5
assert cohens_kappa([1, 0, 1, 0], [1, 1, 0, 0]) == 0.0
assert cohens_kappa(["p"] * 4, ["p"] * 4) == 1.0
assert cohens_kappa(["p"] * 9 + ["f"], ["p"] * 10) == 0.0, "a judge that always says pass agrees 90% but kappa is 0"
for bad in (([1], [1, 2]), ([], [])):
    try:
        cohens_kappa(*bad)
        raise AssertionError("expected ValueError")
    except ValueError:
        pass
