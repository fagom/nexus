# %% [task] Harder: late events and watermarks
# Write `windows(events, size, lateness)`: events are `(time, id)` in arrival order. Count distinct ids per
# tumbling window. The watermark is the largest time seen minus `lateness`; an event whose window has
# already ended at or before the watermark is dropped. Return `(counts_by_start, dropped)`.
# %% [starter]
def windows(events, size, lateness):
    counts = {}
    for t, _ in events:
        counts[t - t % size] = counts.get(t - t % size, 0) + 1
    return counts, 0
# %% [solution]
def windows(events, size, lateness):
    seen, newest, dropped = {}, float("-inf"), 0
    for t, i in events:
        start = t - t % size
        if start + size <= newest - lateness:
            dropped += 1
            continue
        seen.setdefault(start, set()).add(i)
        newest = max(newest, t)
    return {s: len(v) for s, v in seen.items()}, dropped
# %% [check]
events = [(1, "a"), (2, "b"), (2, "b"), (12, "c"), (9, "d"), (25, "e"), (8, "late"), (19, "f")]
assert windows(events, 10, 5) == ({0: 3, 10: 1, 20: 1}, 2), windows(events, 10, 5)
assert windows([], 10, 0) == ({}, 0)
