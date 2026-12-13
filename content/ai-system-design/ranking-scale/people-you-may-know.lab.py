# %% [lab] 40 | Friends of friends
# %%
friends = {"a": {"b", "c", "hub"}, "b": {"a", "d", "hub"}, "c": {"a", "d", "e", "hub"}, "d": {"b", "c"},
           "e": {"c"}, "f": {"hub"}, "hub": {"a", "b", "c", "f"}}
friends["a"]
# %% [task] Rank by shared friends, discounting hubs
# Write `suggest(user, k=3)`: candidates are friends of friends who are not the user or already friends;
# score each by `sum(1 / log(degree of the shared friend))` (Adamic–Adar). Ties: name.
# %% [starter]
def suggest(user, k=3):
    return []
# %% [solution]
import math

def suggest(user, k=3):
    scores = {}
    for m in friends[user]:
        for c in friends[m]:
            if c != user and c not in friends[user]:
                scores[c] = scores.get(c, 0) + 1 / math.log(len(friends[m]))
    return sorted(scores, key=lambda c: (-scores[c], c))[:k]
# %% [check]
assert suggest("a") == ["d", "e", "f"], suggest("a")
assert suggest("a", 1) == ["d"]
assert not set(suggest("c", 10)) & (friends["c"] | {"c"})
