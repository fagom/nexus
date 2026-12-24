# %% [task] Harder: build the sequence correctly
# Write `sequence(events, now, length)`: events are `(time, event_id, item)` in any order, possibly
# repeated. Return the last `length` items before `now`, oldest first, one per event id, padded at the
# front with `0`.
# %% [starter]
def sequence(events, now, length):
    return [item for _, _, item in events][-length:]
# %% [solution]
def sequence(events, now, length):
    unique = {e: (t, e, item) for t, e, item in events if t < now}
    items = [item for _, _, item in sorted(unique.values())][-length:] if length else []
    return [0] * (length - len(items)) + items
# %% [check]
ev = [(30, "c", 3), (10, "a", 1), (20, "b", 2), (10, "a", 1), (99, "f", 9)]
assert sequence(ev, 40, 5) == [0, 0, 1, 2, 3]
assert sequence(ev, 40, 2) == [2, 3] and sequence(ev, 30, 2) == [1, 2]
assert sequence([], 1, 2) == [0, 0] and sequence(ev, 40, 0) == []
