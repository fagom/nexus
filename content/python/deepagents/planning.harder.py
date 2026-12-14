# %% [task] Harder: plans that stay honest
# Write `update(plan, new)`: plans are lists of `{"content", "status"}`. Accept `new` only if at most one
# item is `"in_progress"`, no previously `"completed"` item disappears or reverts, and statuses are valid.
# Return `new`, otherwise raise `ValueError`.
# %% [starter]
def update(plan, new):
    return new
# %% [solution]
def update(plan, new):
    if any(t["status"] not in ("pending", "in_progress", "completed") for t in new):
        raise ValueError("bad status")
    if sum(t["status"] == "in_progress" for t in new) > 1:
        raise ValueError("one thing at a time")
    after = {t["content"]: t["status"] for t in new}
    if any(t["status"] == "completed" and after.get(t["content"]) != "completed" for t in plan):
        raise ValueError("completed work was lost")
    return new
# %% [check]
def item(c, s):
    return {"content": c, "status": s}
plan = [item("a", "completed"), item("b", "pending")]
assert update(plan, [item("a", "completed"), item("b", "in_progress")])
for bad in ([item("b", "pending")], [item("a", "pending")], [item("a", "completed"), item("b", "done")],
            [item("a", "completed"), item("b", "in_progress"), item("c", "in_progress")]):
    try:
        update(plan, bad)
        raise AssertionError(f"accepted {bad}")
    except ValueError:
        pass
