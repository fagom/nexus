# %% [task] Harder: metrics with nothing to divide by
# Write `report(labels, preds, groups)`: per group, `(precision, recall, n)`, with `None` where the value is
# undefined. Raise `ValueError` if the lengths differ.
# %% [starter]
def report(labels, preds, groups):
    tp = sum(y and p for y, p in zip(labels, preds))
    return {g: (tp / sum(preds), tp / sum(labels), len(labels)) for g in groups}
# %% [solution]
def report(labels, preds, groups):
    if not len(labels) == len(preds) == len(groups):
        raise ValueError("lengths differ")
    out = {}
    for g in set(groups):
        rows = [(y, p) for y, p, h in zip(labels, preds, groups) if h == g]
        tp = sum(y and p for y, p in rows)
        said, real = sum(p for _, p in rows), sum(y for y, _ in rows)
        out[g] = (tp / said if said else None, tp / real if real else None, len(rows))
    return out
# %% [check]
out = report([1, 0, 1, 0, 0], [1, 1, 0, 0, 0], ["a", "a", "a", "b", "b"])
assert out == {"a": (0.5, 0.5, 3), "b": (None, None, 2)}, out
try:
    report([1], [1, 0], ["a"])
    raise AssertionError("lengths")
except ValueError:
    pass
