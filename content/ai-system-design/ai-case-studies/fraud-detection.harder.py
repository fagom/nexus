# %% [task] Harder: events arrive late and twice
# Write class `Velocity(window)` with `add(event_id, card, at)` and `count(card, now)`: number of distinct
# events for the card with `now - window < at <= now`. Duplicated ids count once and order of arrival
# does not matter.
# %% [starter]
class Velocity:
    def __init__(self, window):
        self.n = {}

    def add(self, event_id, card, at):
        self.n[card] = self.n.get(card, 0) + 1

    def count(self, card, now):
        return self.n.get(card, 0)
# %% [solution]
class Velocity:
    def __init__(self, window):
        self.window, self.events = window, {}

    def add(self, event_id, card, at):
        self.events.setdefault(card, {})[event_id] = at

    def count(self, card, now):
        return sum(now - self.window < at <= now for at in self.events.get(card, {}).values())
# %% [check]
v = Velocity(60)
for e, at in [("a", 100), ("b", 50), ("a", 100), ("c", 10), ("d", 130)]:
    v.add(e, "card", at)
assert v.count("card", 100) == 2, "a and b; not the old one, not the future one"
assert v.count("card", 110) == 1, "the window is open at the start"
assert v.count("card", 130) == 2 and v.count("other", 130) == 0
