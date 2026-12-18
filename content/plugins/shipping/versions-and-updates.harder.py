# %% [task] Harder: Choose the bump
# Write `suggest_bump(old, new)` for two inventories shaped `{"skills": [...], "agents": [...], "hooks": [...], "servers": [...], "options": {name: type}}`. Return `"major"` when anything present in `old` is gone from `new`, or an option's type changed, or a new option was added that has no default (the new inventory marks a required option by listing it in `"required"`, a list of option names);
# otherwise `"minor"` when anything was added (any list or an option); otherwise `"patch"`. A missing key counts as empty.
# %% [starter]
def suggest_bump(old, new):
    return "patch"
# %% [hint]
# Compare sets for each list, and the dict for options.
# %% [solution]
def suggest_bump(old, new):
    kinds = ("skills", "agents", "hooks", "servers")
    removed = any(set(old.get(k, [])) - set(new.get(k, [])) for k in kinds)
    oo, no = old.get("options", {}), new.get("options", {})
    removed = removed or any(k not in no for k in oo) or any(no[k] != oo[k] for k in oo if k in no)
    required_new = any(k not in oo for k in new.get("required", []))
    if removed or required_new:
        return "major"
    added = any(set(new.get(k, [])) - set(old.get(k, [])) for k in kinds) or any(k not in oo for k in no)
    return "minor" if added else "patch"
# %% [check]
base = {"skills": ["review", "ship"], "agents": ["reviewer"], "hooks": ["PreToolUse"], "servers": [], "options": {"region": "string"}}
import copy
assert suggest_bump(base, copy.deepcopy(base)) == "patch"
a = copy.deepcopy(base); a["skills"].append("deploy"); assert suggest_bump(base, a) == "minor"
b = copy.deepcopy(base); b["skills"].remove("ship"); assert suggest_bump(base, b) == "major"
c = copy.deepcopy(base); c["options"]["region"] = "number"; assert suggest_bump(base, c) == "major"
d = copy.deepcopy(base); d["options"]["token"] = "string"; assert suggest_bump(base, d) == "minor"
e = copy.deepcopy(d); e["required"] = ["token"]; assert suggest_bump(base, e) == "major"
f = copy.deepcopy(base); f["options"] = {}; assert suggest_bump(base, f) == "major"
g = copy.deepcopy(base); g["hooks"] = ["PreToolUse", "Stop"]; g["skills"] = ["ship", "review"]; assert suggest_bump(base, g) == "minor"
