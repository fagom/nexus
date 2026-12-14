# %% [task] Harder: deletes and shards
# Write `search(shards, deleted, k)`: each shard returns `(score, id)` pairs sorted best first, or `None` if
# it timed out. Return `(ids, complete)`: the best `k` non-deleted distinct ids, and whether every shard
# answered.
# %% [starter]
def search(shards, deleted, k):
    hits = sorted((h for s in shards if s for h in s), reverse=True)
    return [i for _, i in hits[:k]], True
# %% [solution]
def search(shards, deleted, k):
    hits = sorted((h for s in shards if s is not None for h in s), key=lambda h: -h[0])
    ids = []
    for _, i in hits:
        if i not in deleted and i not in ids:
            ids.append(i)
    return ids[:k], all(s is not None for s in shards)
# %% [check]
shards = [[(0.9, "a"), (0.5, "b")], [(0.95, "gone"), (0.9, "a"), (0.4, "c")], None]
assert search(shards, {"gone"}, 3) == (["a", "b", "c"], False)
assert search(shards[:2], set(), 2) == (["gone", "a"], True)
assert search([[]], set(), 5) == ([], True)
