# %% [task] Harder: threads belong to someone
# Write class `Store` with `append(user, thread, message)` and `history(user, thread)`. A thread belongs to
# the first user who writes to it; anyone else gets `PermissionError`. `history` returns a copy limited to
# the last 50 messages.
# %% [starter]
class Store:
    def __init__(self):
        self.threads = {}

    def append(self, user, thread, message):
        self.threads.setdefault(thread, []).append(message)

    def history(self, user, thread):
        return self.threads.get(thread, [])
# %% [solution]
class Store:
    def __init__(self):
        self.threads, self.owners = {}, {}

    def _check(self, user, thread):
        if self.owners.get(thread, user) != user:
            raise PermissionError(thread)

    def append(self, user, thread, message):
        self._check(user, thread)
        self.owners[thread] = user
        self.threads.setdefault(thread, []).append(message)

    def history(self, user, thread):
        self._check(user, thread)
        return self.threads.get(thread, [])[-50:]
# %% [check]
s = Store()
for i in range(60):
    s.append("ada", "t1", i)
h = s.history("ada", "t1")
assert h == list(range(10, 60))
h.append("x")
assert s.history("ada", "t1")[-1] == 59, "return a copy"
for act in (lambda: s.history("bo", "t1"), lambda: s.append("bo", "t1", 1)):
    try:
        act()
        raise AssertionError("another user's thread")
    except PermissionError:
        pass
assert s.history("bo", "new") == []
