# %% [task] Harder: alert on a rate, not on noise
# Write `alert(events, window, minimum, threshold)`: `events` are `(time, blocked)`. Looking at the last
# `window` seconds before the newest event, return True when there are at least `minimum` events and the
# blocked share exceeds `threshold`. No events means False.
# %% [starter]
def alert(events, window, minimum, threshold):
    return any(b for _, b in events)
# %% [solution]
def alert(events, window, minimum, threshold):
    if not events:
        return False
    newest = max(t for t, _ in events)
    recent = [b for t, b in events if newest - t < window]
    return len(recent) >= minimum and sum(recent) / len(recent) > threshold
# %% [check]
quiet = [(i, False) for i in range(100)]
assert not alert([], 60, 1, 0.1)
assert not alert([(0, True)], 60, 20, 0.1), "one event is not a rate"
assert not alert(quiet + [(100, True)], 60, 20, 0.1)
assert alert(quiet + [(100 + i, True) for i in range(30)], 60, 20, 0.1)
assert not alert([(i, True) for i in range(30)] + [(1000 + i, False) for i in range(30)], 60, 20, 0.1), "old events do not count"
