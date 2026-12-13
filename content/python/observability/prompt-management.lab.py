# %% [lab] 25 | A tiny prompt registry
# %%
template = "Summarise for a {audience}: {text}"
template.format(audience="manager", text="the outage lasted 12 minutes")
# %% [task] Versions and labels
# Write `Prompts` with `add(name, text) -> version` (1, 2, …), `release(name, version, label="production")`
# and `get(name, label="production") -> (version, text)`. Releasing an unknown version raises `KeyError`.
# %% [starter]
class Prompts:
    def add(self, name, text):
        return 1
# %% [solution]
class Prompts:
    def __init__(self):
        self.versions, self.labels = {}, {}

    def add(self, name, text):
        self.versions.setdefault(name, []).append(text)
        return len(self.versions[name])

    def release(self, name, version, label="production"):
        if not 1 <= version <= len(self.versions.get(name, [])):
            raise KeyError((name, version))
        self.labels[name, label] = version

    def get(self, name, label="production"):
        version = self.labels[name, label]
        return version, self.versions[name][version - 1]
# %% [check]
p = Prompts()
assert (p.add("s", "one"), p.add("s", "two")) == (1, 2)
p.release("s", 1)
p.release("s", 2, "staging")
assert p.get("s") == (1, "one") and p.get("s", "staging") == (2, "two")
p.release("s", 2)
assert p.get("s") == (2, "two")
p.release("s", 1)
assert p.get("s") == (1, "one"), "Rolling back is moving the label"
try:
    p.release("s", 3)
except KeyError:
    pass
else:
    raise AssertionError("Releasing a missing version should raise KeyError")
