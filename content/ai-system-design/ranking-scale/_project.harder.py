# %% [task] Harder: a stage fails
# Write `pipeline(sources, rank, k)`: each source is a function returning ids, possibly raising
# `TimeoutError`. Merge the sources that answer (round-robin, no duplicates), order by `rank(id)`, and if
# `rank` raises, keep the merged order. Return `(ids[:k], degraded)`.
# %% [starter]
def pipeline(sources, rank, k):
    ids = [i for s in sources for i in s()]
    return sorted(ids, key=rank, reverse=True)[:k], False
# %% [solution]
def pipeline(sources, rank, k):
    lists, degraded = [], False
    for source in sources:
        try:
            lists.append(source())
        except TimeoutError:
            degraded = True
    merged = []
    for pos in range(max(map(len, lists), default=0)):
        for found in lists:
            if pos < len(found) and found[pos] not in merged:
                merged.append(found[pos])
    try:
        merged = sorted(merged, key=rank, reverse=True)
    except TimeoutError:
        degraded = True
    return merged[:k], degraded
# %% [check]
def down(*a):
    raise TimeoutError
a, b = lambda: [1, 2, 3], lambda: [3, 4]
assert pipeline([a, b], lambda i: i, 3) == ([4, 3, 2], False)
assert pipeline([a, down], lambda i: i, 5) == ([3, 2, 1], True)
assert pipeline([a, b], down, 3) == ([1, 3, 2], True)
assert pipeline([down], lambda i: i, 3) == ([], True)
