# %% [task] Harder: memory that expires and can be erased
# Write class `Facts(ttl)` with `set(user, key, value, now, source)`, `get(user, key, now)` and
# `forget(user)`. A newer value replaces an older one; facts older than `ttl` are gone; a fact from
# `"document"` must never overwrite one the `"user"` stated.
# %% [starter]
class Facts:
    def __init__(self, ttl):
        self.data = {}

    def set(self, user, key, value, now, source):
        self.data[key] = value

    def get(self, user, key, now):
        return self.data.get(key)

    def forget(self, user):
        pass
# %% [solution]
class Facts:
    def __init__(self, ttl):
        self.ttl, self.data = ttl, {}

    def get(self, user, key, now):
        entry = self.data.get(user, {}).get(key)
        return entry[0] if entry and now - entry[1] < self.ttl else None

    def set(self, user, key, value, now, source):
        entry = self.data.get(user, {}).get(key)
        if source != "user" and entry and entry[2] == "user" and now - entry[1] < self.ttl:
            return
        self.data.setdefault(user, {})[key] = (value, now, source)

    def forget(self, user):
        self.data.pop(user, None)
# %% [check]
m = Facts(100)
m.set("ada", "city", "Pune", 0, "user")
m.set("ada", "city", "Mars", 1, "document")
assert m.get("ada", "city", 2) == "Pune", "a document cannot override the user"
assert m.get("bo", "city", 2) is None, "another user's memory"
assert m.get("ada", "city", 100) is None, "expired"
m.set("ada", "city", "Goa", 101, "document")
assert m.get("ada", "city", 102) == "Goa"
m.forget("ada")
assert m.get("ada", "city", 102) is None
