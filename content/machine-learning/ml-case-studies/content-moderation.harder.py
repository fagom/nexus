# %% [task] Harder: the queue is longer than the reviewers
# Write `triage(items, capacity)`: each is `(id, score, views_per_hour)`. Remove automatically when score
# >= 0.95. Of the rest with score >= 0.5, send the `capacity` with the highest score × views to review;
# the others are `"limited"`. Below 0.5 is allowed. Return dict `removed`, `review`, `limited` (id lists).
# %% [starter]
def triage(items, capacity):
    return {"removed": [], "review": [i for i, s, v in items if s >= 0.5], "limited": []}
# %% [solution]
def triage(items, capacity):
    removed = [i for i, s, _ in items if s >= 0.95]
    unsure = sorted((x for x in items if 0.5 <= x[1] < 0.95), key=lambda x: -x[1] * x[2])
    return {"removed": removed, "review": [x[0] for x in unsure[:capacity]], "limited": [x[0] for x in unsure[capacity:]]}
# %% [check]
items = [("viral", 0.6, 10000), ("sure", 0.99, 1), ("quiet", 0.9, 10), ("fine", 0.1, 99999), ("mid", 0.7, 500)]
assert triage(items, 2) == {"removed": ["sure"], "review": ["viral", "mid"], "limited": ["quiet"]}
assert triage(items, 0)["limited"] == ["viral", "mid", "quiet"]
