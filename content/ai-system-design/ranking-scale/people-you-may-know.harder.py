# %% [task] Harder: respect blocks and hubs
# Write `suggest(graph, user, blocked, k, hub=1000)`: rank friends of friends by the number of mutual
# friends, then id. Exclude friends, the user, and anyone blocked in either direction (`blocked` is a set of
# pairs). Do not expand through friends who have more than `hub` friends.
# %% [starter]
from collections import Counter

def suggest(graph, user, blocked, k, hub=1000):
    c = Counter(f for friend in graph[user] for f in graph[friend])
    return [i for i, _ in c.most_common(k)]
# %% [solution]
from collections import Counter

def suggest(graph, user, blocked, k, hub=1000):
    friends = graph.get(user, set())
    counts = Counter()
    for friend in friends:
        others = graph.get(friend, set())
        if len(others) <= hub:
            counts.update(others)
    bad = friends | {user} | {b for a, b in blocked if a == user} | {a for a, b in blocked if b == user}
    return sorted((i for i in counts if i not in bad), key=lambda i: (-counts[i], i))[:k]
# %% [check]
g = {"me": {"a", "b", "hub"}, "a": {"me", "x", "y", "z"}, "b": {"me", "x", "y"}, "hub": {"me", "w", "q", "r", "s", "t"}}
assert suggest(g, "me", set(), 5, hub=4) == ["x", "y", "z"]
assert suggest(g, "me", {("x", "me"), ("me", "y")}, 5, hub=4) == ["z"]
assert suggest(g, "nobody", set(), 3) == []
