# %% [lab] 35 | Scopes and sources
# %%
user = {"enabledPlugins": {"review-kit@team": True, "fmt@team": True, "old@team": True}}
project = {"enabledPlugins": {"fmt@team": False, "ci-helper@team": True}}
local = {"enabledPlugins": {"old@team": False, "fmt@team": True}}
print(sorted(user["enabledPlugins"]))
# %% [task] Parse a plugin reference
# Write `parse_plugin_ref(ref)` returning `(name, marketplace)`. `"review-kit@team"` gives `("review-kit", "team")` and `"review-kit"` gives `("review-kit", None)`. Raise `ValueError` for an empty string, an empty name or marketplace (`"@team"`, `"a@"`), or more than one `@`.
# %% [starter]
def parse_plugin_ref(ref):
    return (ref, None)
# %% [hint]
# `ref.split("@")`.
# %% [solution]
def parse_plugin_ref(ref):
    parts = ref.split("@")
    if len(parts) > 2 or not parts[0] or (len(parts) == 2 and not parts[1]):
        raise ValueError(f"bad plugin reference: {ref!r}")
    return (parts[0], parts[1] if len(parts) == 2 else None)
# %% [check]
assert parse_plugin_ref("review-kit@team") == ("review-kit", "team")
assert parse_plugin_ref("review-kit") == ("review-kit", None)
for bad in ("", "@team", "a@", "a@b@c", "@"):
    try:
        parse_plugin_ref(bad)
        raise AssertionError(f"expected ValueError for {bad!r}")
    except ValueError:
        pass
# %% [task] Which plugins are enabled
# Write `enabled_plugins(user, project, local)`. Each argument is a settings dict that may have an `enabledPlugins` map from plugin id to a boolean. For each id the most specific layer that mentions it decides (local, then project, then user).
# Return the sorted list of ids whose deciding value is true.
# %% [starter]
def enabled_plugins(user, project, local):
    return []
# %% [hint]
# Merge the three maps in order user, project, local so later ones overwrite earlier ones.
# %% [solution]
def enabled_plugins(user, project, local):
    merged = {}
    for layer in (user, project, local):
        merged.update(layer.get("enabledPlugins", {}))
    return sorted(k for k, v in merged.items() if v)
# %% [check]
assert enabled_plugins(user, project, local) == ["ci-helper@team", "fmt@team", "review-kit@team"], enabled_plugins(user, project, local)
assert enabled_plugins(user, project, {}) == ["ci-helper@team", "old@team", "review-kit@team"]
assert enabled_plugins({}, {}, {}) == []
assert enabled_plugins({"enabledPlugins": {"a@m": True}}, {"enabledPlugins": {"a@m": False}}, {}) == []
