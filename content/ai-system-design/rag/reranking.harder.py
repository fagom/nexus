# %% [task] Harder: the reranker is too slow
# Write `rerank(candidates, scorer, k)`: order by `scorer(text)`. If `scorer` raises `TimeoutError` at any
# point, return the first `k` in the original order. Drop duplicate texts, and score each text once.
# %% [starter]
def rerank(candidates, scorer, k):
    return sorted(candidates, key=scorer, reverse=True)[:k]
# %% [solution]
def rerank(candidates, scorer, k):
    unique = list(dict.fromkeys(candidates))
    try:
        scores = {c: scorer(c) for c in unique}
    except TimeoutError:
        return unique[:k]
    return sorted(unique, key=lambda c: -scores[c])[:k]
# %% [check]
calls = []
def scorer(t):
    calls.append(t)
    return len(t)
assert rerank(["a", "ccc", "a", "bb", "ccc"], scorer, 2) == ["ccc", "bb"] and len(calls) == 3
def slow(t):
    if t == "bb":
        raise TimeoutError
    return 1
assert rerank(["a", "bb", "a", "ccc"], slow, 2) == ["a", "bb"]
