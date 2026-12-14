# %% [task] Harder: new items and version mismatch
# Write `candidates(user, index, fresh, k)`: `user` is `{"vector", "version"}`, `index` is `{"version",
# "items": {id: vector}}`. Return the top items by dot product, reserving the last `len(fresh)` places (at
# most `k`) for new item ids not already chosen. Raise `ValueError` if versions differ.
# %% [starter]
def candidates(user, index, fresh, k):
    score = lambda i: sum(a * b for a, b in zip(user["vector"], index["items"][i]))
    return sorted(index["items"], key=score, reverse=True)[:k]
# %% [solution]
def candidates(user, index, fresh, k):
    if user["version"] != index["version"]:
        raise ValueError("model versions differ")
    score = lambda i: sum(a * b for a, b in zip(user["vector"], index["items"][i]))
    new = list(dict.fromkeys(fresh))[:k]
    top = [i for i in sorted(index["items"], key=score, reverse=True) if i not in new]
    return top[: k - len(new)] + new
# %% [check]
idx = {"version": 2, "items": {"a": [1, 0], "b": [0.5, 0], "c": [0, 1]}}
u = {"vector": [1, 0], "version": 2}
assert candidates(u, idx, [], 2) == ["a", "b"]
assert candidates(u, idx, ["n", "n"], 3) == ["a", "b", "n"]
assert candidates(u, idx, ["a"], 2) == ["b", "a"]
try:
    candidates({**u, "version": 3}, idx, [], 1)
    raise AssertionError("mismatch")
except ValueError:
    pass
