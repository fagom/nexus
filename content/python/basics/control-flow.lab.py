# %% [lab] 20 | Loops and matching
# %%
names, scores = ["ada", "lin", "sam"], [91, 78, 85]
for rank, (name, score) in enumerate(sorted(zip(names, scores), key=lambda p: -p[1]), start=1):
    print(rank, name, score)
# %%
def first_over(values, limit):
    for v in values:
        if v > limit:
            break
    else:
        return "none"
    return v

first_over(scores, 80), first_over(scores, 99)
# %% [task] Route events
# Write `describe(event)` using `match`:
# `{"type": "click", "x": x, "y": y}` gives `"click at x,y"`; `{"type": "key", "key": k}` gives `"key k"`;
# anything else gives `"unknown"`.
# %% [starter]
def describe(event):
    return "unknown"
# %% [solution]
def describe(event):
    match event:
        case {"type": "click", "x": x, "y": y}:
            return f"click at {x},{y}"
        case {"type": "key", "key": k}:
            return f"key {k}"
        case _:
            return "unknown"
# %% [check]
assert describe({"type": "click", "x": 1, "y": 2}) == "click at 1,2"
assert describe({"type": "key", "key": "q"}) == "key q"
assert describe({"type": "click"}) == "unknown" and describe(3) == "unknown", "Fall through to 'unknown'"
