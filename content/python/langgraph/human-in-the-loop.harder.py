# %% [task] Harder: approval that cannot be replayed
# Write class `Approvals`: `request(action)` returns an id; `decide(id, approver, approve, now)`;
# `execute(id, action, now, run)` calls `run(action)` only if approved by someone, less than 60 seconds
# ago, for the same action, and not already executed. Return True when it ran.
# %% [starter]
class Approvals:
    def __init__(self):
        self.items = {}

    def request(self, action):
        self.items[len(self.items)] = None
        return len(self.items) - 1

    def decide(self, id, approver, approve, now):
        self.items[id] = approve

    def execute(self, id, action, now, run):
        if self.items[id]:
            run(action)
            return True
        return False
# %% [solution]
class Approvals:
    def __init__(self):
        self.items = {}

    def request(self, action):
        id = len(self.items)
        self.items[id] = {"action": dict(action), "at": None, "done": False}
        return id

    def decide(self, id, approver, approve, now):
        self.items[id]["at"] = now if approve else None

    def execute(self, id, action, now, run):
        item = self.items.get(id)
        if not item or item["done"] or item["at"] is None or now - item["at"] >= 60 or item["action"] != action:
            return False
        item["done"] = True
        run(action)
        return True
# %% [check]
ran = []
a = Approvals()
act = {"pay": 10}
i = a.request(act)
assert not a.execute(i, act, 0, ran.append), "not yet approved"
a.decide(i, "bo", True, 0)
assert not a.execute(i, {"pay": 999}, 1, ran.append), "a different action"
assert a.execute(i, {"pay": 10}, 1, ran.append)
assert not a.execute(i, act, 2, ran.append), "only once"
j = a.request(act)
a.decide(j, "bo", True, 0)
assert not a.execute(j, act, 61, ran.append), "stale"
assert ran == [{"pay": 10}]
