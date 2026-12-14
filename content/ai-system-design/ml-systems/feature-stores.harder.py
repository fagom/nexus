# %% [task] Harder: features have a shelf life
# Write `lookup(history, at, max_age, delay)`: `history` is `(event_time, value)` in any order. A value is
# usable at `at` only once it has arrived (`event_time + delay <= at`) and if it is no older than
# `max_age`. Return the newest usable value or `None`.
# %% [starter]
def lookup(history, at, max_age, delay):
    return history[-1][1]
# %% [solution]
def lookup(history, at, max_age, delay):
    usable = [(t, v) for t, v in history if t + delay <= at and at - t <= max_age]
    return max(usable, key=lambda x: x[0])[1] if usable else None
# %% [check]
h = [(100, "c"), (10, "a"), (50, "b")]
assert lookup(h, 105, 100, 0) == "c"
assert lookup(h, 105, 100, 10) == "b", "c has not arrived yet"
assert lookup(h, 49, 100, 0) == "a", "no looking into the future"
assert lookup(h, 500, 100, 0) is None and lookup([], 1, 1, 0) is None
