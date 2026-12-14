# %% [task] Harder: find where the time went
# Write `slowest(spans)`: spans are `{"id", "parent", "name", "ms"}`. Return the name with the largest
# **self** time (own `ms` minus its direct children). A span whose parent is not in the list counts
# as a root. Ties go to the first. Empty input returns `None`.
# %% [starter]
def slowest(spans):
    return max(spans, key=lambda s: s["ms"])["name"] if spans else None
# %% [solution]
def slowest(spans):
    children = {}
    for s in spans:
        children[s["parent"]] = children.get(s["parent"], 0) + s["ms"]
    if not spans:
        return None
    return max(spans, key=lambda s: s["ms"] - children.get(s["id"], 0))["name"]
# %% [check]
spans = [{"id": 1, "parent": None, "name": "request", "ms": 1000},
         {"id": 2, "parent": 1, "name": "retrieve", "ms": 200},
         {"id": 3, "parent": 1, "name": "agent", "ms": 750},
         {"id": 4, "parent": 3, "name": "model", "ms": 600}]
assert slowest(spans) == "model"
assert slowest([]) is None
assert slowest([{"id": 9, "parent": 77, "name": "orphan", "ms": 1}]) == "orphan"
