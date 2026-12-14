# %% [task] Harder: publish without breaking callers
# Write `promote(registry, name, version, required, score, minimum)`: `registry[name]` has `"versions"`
# (number to template) and `"production"`. Move the label only if the template uses exactly the required
# `{variables}` and `score(template) >= minimum`. Return the previous version, else raise `ValueError`.
# %% [starter]
def promote(registry, name, version, required, score, minimum):
    old = registry[name]["production"]
    registry[name]["production"] = version
    return old
# %% [solution]
import string

def promote(registry, name, version, required, score, minimum):
    entry = registry[name]
    template = entry["versions"].get(version)
    if template is None:
        raise ValueError("no such version")
    used = {field for _, field, _, _ in string.Formatter().parse(template) if field is not None}
    if used != set(required):
        raise ValueError(f"variables {sorted(used)} do not match")
    if score(template) < minimum:
        raise ValueError("below the bar")
    old, entry["production"] = entry["production"], version
    return old
# %% [check]
reg = {"p": {"production": 1, "versions": {1: "Hi {name}", 2: "Hello {name}!", 3: "Hello {nom}", 4: "{name} bad"}}}
score = lambda t: 0.2 if "bad" in t else 0.9
for v in (3, 4, 9):
    try:
        promote(reg, "p", v, ["name"], score, 0.8)
        raise AssertionError(v)
    except ValueError:
        pass
assert reg["p"]["production"] == 1
assert promote(reg, "p", 2, ["name"], score, 0.8) == 1 and reg["p"]["production"] == 2
