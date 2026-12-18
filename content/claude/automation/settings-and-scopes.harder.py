# %% [task] Harder: What a folder may change
# Write `apply_trust(layers, trusted)`. `layers` is a dict with the keys `user`, `project` and `local` (settings dicts). When `trusted` is False,
# remove `permissions.allow` from `project` and `local`. In every case remove `permissions.defaultMode` from `project` and `local` when it is `auto`
# or `bypassPermissions`. Return a new dict of the same shape without changing the input. `deny` and `ask` always stay.
# %% [starter]
def apply_trust(layers, trusted):
    return layers
# %% [hint]
# Use `copy.deepcopy`, then `pop` the keys from the copied `permissions` dicts.
# %% [solution]
import copy

def apply_trust(layers, trusted):
    out = copy.deepcopy(layers)
    for name in ("project", "local"):
        perms = out.get(name, {}).get("permissions")
        if not perms:
            continue
        if not trusted:
            perms.pop("allow", None)
        if perms.get("defaultMode") in ("auto", "bypassPermissions"):
            perms.pop("defaultMode")
    return out
# %% [check]
layers = {"user": user, "project": {"permissions": {"allow": ["Bash(rm *)"], "deny": ["Read(./.env)"], "defaultMode": "bypassPermissions"}},
          "local": {"permissions": {"defaultMode": "acceptEdits", "ask": ["Bash(git push *)"]}}}
snap = copy.deepcopy(layers) if "copy" in globals() else None
u = apply_trust(layers, False)
assert u["project"]["permissions"] == {"deny": ["Read(./.env)"]}, u["project"]
assert u["local"]["permissions"] == {"defaultMode": "acceptEdits", "ask": ["Bash(git push *)"]}, "ask and a safe mode stay"
t = apply_trust(layers, True)
assert t["project"]["permissions"] == {"allow": ["Bash(rm *)"], "deny": ["Read(./.env)"]}, "trusted: allow stays, bypass is still dropped"
assert layers["project"]["permissions"]["defaultMode"] == "bypassPermissions", "input must not change"
