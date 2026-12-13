# %% [lab] 45 | Windowed counts that match offline
# %%
events = [(1, "u"), (20, "u"), (59, "v"), (61, "u"), (130, "u"), (135, "u")]
events     # (seconds, user)
# %% [task] Online store versus the backfill
# Write `Window(size)` with `add(ts, user)` and `count(user, now)` = events in `(now - size, now]`, and
# `offline(events, user, now, size)` computing the same from the full log. They must always agree.
# %% [starter]
class Window:
    def __init__(self, size):
        self.size = size

    def add(self, ts, user):
        pass

    def count(self, user, now):
        return 0

def offline(events, user, now, size):
    return 0
# %% [solution]
from collections import deque

class Window:
    def __init__(self, size):
        self.size, self.seen = size, {}

    def add(self, ts, user):
        self.seen.setdefault(user, deque()).append(ts)

    def count(self, user, now):
        q = self.seen.get(user, deque())
        while q and q[0] <= now - self.size:
            q.popleft()
        return sum(t <= now for t in q)

def offline(events, user, now, size):
    return sum(u == user and now - size < ts <= now for ts, u in events)
# %% [check]
w, i = Window(60), 0
for now in (1, 30, 60, 61, 119, 135, 189, 196):
    while i < len(events) and events[i][0] <= now:
        w.add(*events[i]); i += 1
    assert w.count("u", now) == offline(events, "u", now, 60), f"at {now}: {w.count('u', now)} online vs {offline(events, 'u', now, 60)} offline"
assert offline(events, "u", 61, 60) == 2 and w.count("nobody", 200) == 0
