# %% [lab] 40 | Cost and state
# %%
import json
components = {"skills": {"review": "Review a diff for real bugs. Use when asked to review changes or a pull request.", "ship": "Run the release checklist and tag a release. Use when asked to ship."},
              "agents": {"reviewer": "Independent reviewer. Use proactively after changes."}}

class FakeFS:
    def __init__(self):
        self.files = {}
    def read(self, path):
        if path not in self.files:
            raise FileNotFoundError(path)
        return self.files[path]
    def write(self, path, text):
        self.files[path] = text
    def rename(self, src, dst):
        self.files[dst] = self.files.pop(src)

fs = FakeFS()
print(sorted(components))
# %% [task] Count the standing cost
# Write `context_cost(components, chars_per_token=4)` returning `{"items": {"<kind>:<name>": tokens}, "total": tokens}`. An item's tokens are `ceil((len(name) + len(description)) / chars_per_token)`, and `total` is their sum. Items are listed in the order of the input.
# %% [starter]
def context_cost(components, chars_per_token=4):
    return {"items": {}, "total": 0}
# %% [hint]
# `math.ceil`, and loop over kinds then names.
# %% [solution]
import math

def context_cost(components, chars_per_token=4):
    items = {}
    for kind, group in components.items():
        for name, desc in group.items():
            items[f"{kind}:{name}"] = math.ceil((len(name) + len(desc)) / chars_per_token)
    return {"items": items, "total": sum(items.values())}
# %% [check]
c = context_cost(components)
assert list(c["items"]) == ["skills:review", "skills:ship", "agents:reviewer"], c
assert c["items"]["skills:review"] == -(-(6 + len(components["skills"]["review"])) // 4)
assert c["total"] == sum(c["items"].values()) and c["total"] > 40
assert context_cost({}) == {"items": {}, "total": 0}
assert context_cost({"skills": {"a": "bcd"}}, chars_per_token=2)["total"] == 2
# %% [task] Read and write state safely
# Write `load_state(fs, path, default)` returning the parsed JSON object at `path`, or a copy of `default` when the file is missing, is not valid JSON, or is not a JSON object. Write `save_state(fs, path, data)` that writes the JSON (with `sort_keys=True`) to `path + ".tmp"` and then renames it to `path`, so `path` never holds partial content.
# %% [starter]
def load_state(fs, path, default):
    return default

def save_state(fs, path, data):
    pass
# %% [hint]
# Catch `FileNotFoundError` and `ValueError` separately from the type check.
# %% [solution]
def load_state(fs, path, default):
    try:
        data = json.loads(fs.read(path))
    except (FileNotFoundError, ValueError):
        return dict(default)
    return data if isinstance(data, dict) else dict(default)

def save_state(fs, path, data):
    fs.write(path + ".tmp", json.dumps(data, sort_keys=True))
    fs.rename(path + ".tmp", path)
# %% [check]
d = {"count": 0}
assert load_state(fs, "/data/s.json", d) == {"count": 0} and load_state(fs, "/data/s.json", d) is not d
save_state(fs, "/data/s.json", {"count": 3, "a": 1})
assert fs.files["/data/s.json"] == '{"a": 1, "count": 3}' and "/data/s.json.tmp" not in fs.files
assert load_state(fs, "/data/s.json", d) == {"a": 1, "count": 3}
fs.write("/data/bad.json", "{oops")
assert load_state(fs, "/data/bad.json", d) == d
fs.write("/data/list.json", "[1, 2]")
assert load_state(fs, "/data/list.json", d) == d
