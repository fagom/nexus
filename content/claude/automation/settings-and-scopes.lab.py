# %% [lab] 40 | Merging settings
# %%
user = {"model": "sonnet", "permissions": {"allow": ["Bash(npm test)"], "deny": ["Read(./.env)"]}}
project = {"model": "opus", "permissions": {"allow": ["Bash(npm run build)"]}, "fallbackModel": "sonnet"}
local = {"permissions": {"allow": ["Bash(npm test)", "Bash(git status)"]}}
print(sorted(user))
# %% [task] Merge the layers
# Write `merge_settings(layers)`. `layers` is a list of settings dicts from LOWEST to HIGHEST precedence. Merge dicts key by key (recursively).
# A scalar takes the value from the highest layer that sets it. A list is combined: the items of every layer in order, without duplicates.
# The keys `fallbackModel` and `modelPicker` (at the top level) take the whole value from the highest layer that defines them, never merged.
# %% [starter]
def merge_settings(layers):
    return {}
# %% [hint]
# Start with an empty dict and fold each layer in with a recursive helper.
# %% [solution]
WHOLE = {"fallbackModel", "modelPicker"}

def _merge(a, b, top):
    out = dict(a)
    for k, v in b.items():
        if top and k in WHOLE:
            out[k] = v
        elif isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v, False)
        elif isinstance(v, list) and isinstance(out.get(k), list):
            out[k] = out[k] + [x for x in v if x not in out[k]]
        else:
            out[k] = v
    return out

def merge_settings(layers):
    out = {}
    for layer in layers:
        out = _merge(out, layer, True)
    return out
# %% [check]
m = merge_settings([user, project, local])
assert m["model"] == "opus", m
assert m["permissions"]["allow"] == ["Bash(npm test)", "Bash(npm run build)", "Bash(git status)"], m["permissions"]
assert m["permissions"]["deny"] == ["Read(./.env)"]
assert m["fallbackModel"] == "sonnet"
assert merge_settings([{"fallbackModel": "a"}, {"fallbackModel": ["b"]}])["fallbackModel"] == ["b"], "whole value, not merged"
assert merge_settings([]) == {}
# %% [task] Which model
# Write `effective_model(settings, env, flag=None, default="default")`. The `--model` flag wins, then the `ANTHROPIC_MODEL` environment value,
# then the `model` key of the merged settings, then `default`.
# %% [starter]
def effective_model(settings, env, flag=None, default="default"):
    return default
# %% [hint]
# `flag or env.get("ANTHROPIC_MODEL") or settings.get("model") or default`.
# %% [solution]
def effective_model(settings, env, flag=None, default="default"):
    return flag or env.get("ANTHROPIC_MODEL") or settings.get("model") or default
# %% [check]
assert effective_model({"model": "opus"}, {}, None) == "opus"
assert effective_model({"model": "opus"}, {"ANTHROPIC_MODEL": "haiku"}) == "haiku"
assert effective_model({"model": "opus"}, {"ANTHROPIC_MODEL": "haiku"}, "sonnet") == "sonnet"
assert effective_model({}, {}) == "default"
assert effective_model({}, {}, default="x") == "x"
