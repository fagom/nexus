# %% [task] Harder: Migrate stored state
# Write `migrate(state, migrations, target)`. `state` carries a `version` (missing means 0). `migrations` maps a starting version `n` to a function returning the state at version `n + 1`. Apply them in order until `version == target`, returning a new dict (the input must not change). If a needed migration is missing raise `KeyError(n)`;
# if `version` is above `target` raise `ValueError("state is newer than this plugin")`.
# %% [starter]
def migrate(state, migrations, target):
    return state
# %% [hint]
# Loop while the version is below the target, always working on a copy.
# %% [solution]
import copy

def migrate(state, migrations, target):
    s = copy.deepcopy(state)
    v = s.get("version", 0)
    if v > target:
        raise ValueError("state is newer than this plugin")
    while v < target:
        s = migrations[v](s)
        v += 1
        s["version"] = v
    return s
# %% [check]
def m0(s): return {**s, "names": [s["name"]]}
def m1(s):
    s = dict(s); s["names"] = sorted(set(s["names"])); s.pop("name", None); return s
migs = {0: m0, 1: m1}
old = {"name": "a"}
assert migrate(old, migs, 2) == {"names": ["a"], "version": 2}, migrate(old, migs, 2)
assert old == {"name": "a"}
assert migrate({"version": 2, "names": ["x"]}, migs, 2) == {"version": 2, "names": ["x"]}
assert migrate({"version": 1, "name": "z", "names": ["z", "z"]}, migs, 2) == {"version": 2, "names": ["z"]}
for bad, exc in (({"version": 3}, ValueError), ({"version": 0}, KeyError)):
    try:
        migrate(bad, {} if exc is KeyError else migs, 2)
        raise AssertionError("expected " + exc.__name__)
    except exc:
        pass
