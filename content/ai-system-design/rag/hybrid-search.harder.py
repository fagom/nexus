# %% [task] Harder: fuse rankings when one side fails
# Write `fuse(rankings, k=60, top=3)`: reciprocal rank fusion of lists of ids, `None` meaning that
# retriever failed. Count an id once per list, break ties by id, and raise `RuntimeError` if all failed.
# %% [starter]
def fuse(rankings, k=60, top=3):
    return rankings[0][:top]
# %% [solution]
def fuse(rankings, k=60, top=3):
    live = [r for r in rankings if r is not None]
    if not live:
        raise RuntimeError("no retriever available")
    scores = {}
    for ranking in live:
        for rank, i in enumerate(dict.fromkeys(ranking), 1):
            scores[i] = scores.get(i, 0) + 1 / (k + rank)
    return sorted(scores, key=lambda i: (-scores[i], i))[:top]
# %% [check]
assert fuse([["a", "b", "c"], ["c", "b", "d"]]) == ["c", "b", "a"]
assert fuse([None, ["x", "x", "y"]]) == ["x", "y"]
assert fuse([["b"], ["a"]]) == ["a", "b"]
try:
    fuse([None, None])
    raise AssertionError("all failed")
except RuntimeError:
    pass
