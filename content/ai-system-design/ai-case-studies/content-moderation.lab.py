# %% [lab] 40 | Thresholds and a review queue
# %%
policies = {"violence": (0.3, 0.95), "spam": (0.6, 0.9), "safety": (0.1, 0.99)}   # (review at, remove at)
posts = [{"id": 1, "scores": {"violence": 0.97}, "reach": 10},
         {"id": 2, "scores": {"spam": 0.7}, "reach": 100_000},
         {"id": 3, "scores": {"violence": 0.5, "spam": 0.1}, "reach": 500},
         {"id": 4, "scores": {"spam": 0.2}, "reach": 9}]
len(posts)
# %% [task] Act and prioritise
# Write `moderate(posts)` returning `(actions, queue)`: `actions[id]` is `"remove"` if any score reaches that
# policy's remove level, else `"review"` if any reaches review, else `"keep"`. `queue` lists review ids by
# `max score × reach`, largest first.
# %% [starter]
def moderate(posts):
    return {}, []
# %% [solution]
def moderate(posts):
    actions, review = {}, []
    for p in posts:
        hits = p["scores"].items()
        if any(s >= policies[k][1] for k, s in hits):
            actions[p["id"]] = "remove"
        elif any(s >= policies[k][0] for k, s in hits):
            actions[p["id"]] = "review"
            review.append((max(p["scores"].values()) * p["reach"], p["id"]))
        else:
            actions[p["id"]] = "keep"
    return actions, [i for _, i in sorted(review, reverse=True)]
# %% [check]
actions, queue = moderate(posts)
assert actions == {1: "remove", 2: "review", 3: "review", 4: "keep"}, actions
assert queue == [2, 3], queue
