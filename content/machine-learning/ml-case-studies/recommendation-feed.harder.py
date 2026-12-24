# %% [task] Harder: the ranker is slow
# Write `feed(candidates, rank, popular, seen, k)`: order candidates by `rank(item)`; if `rank` raises
# `TimeoutError` for any item use the `popular` list instead. Never show seen items or duplicates, and top
# up from `popular` to `k` items.
# %% [starter]
def feed(candidates, rank, popular, seen, k):
    return sorted(candidates, key=rank, reverse=True)[:k]
# %% [solution]
def feed(candidates, rank, popular, seen, k):
    try:
        ordered = sorted(candidates, key=rank, reverse=True)
    except TimeoutError:
        ordered = []
    out = []
    for item in ordered + popular:
        if item not in seen and item not in out:
            out.append(item)
    return out[:k]
# %% [check]
def slow(x):
    raise TimeoutError
score = {"a": 3, "b": 2, "c": 1}.get
assert feed(["c", "a", "a", "b"], score, ["p", "a", "q"], {"b"}, 4) == ["a", "c", "p", "q"]
assert feed(["c", "a"], slow, ["p", "seen", "q"], {"seen"}, 2) == ["p", "q"]
