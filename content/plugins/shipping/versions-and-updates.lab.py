# %% [lab] 40 | Releases
# %%
plugin_json = {"name": "demo-tools", "version": "0.1.0"}
entry = {"name": "demo-tools", "source": "./plugins/demo-tools", "version": "0.1.0"}
print(plugin_json["version"])
# %% [task] Bump a version
# Write `bump(version, part)` for `MAJOR.MINOR.PATCH` strings. `part` is `major` (reset minor and patch), `minor` (reset patch) or `patch`. Raise `ValueError` for a version that is not three non-negative integers separated by dots, or an unknown part.
# %% [starter]
def bump(version, part):
    return version
# %% [hint]
# Split on `.`, convert to ints, and rebuild the string.
# %% [solution]
def bump(version, part):
    bits = version.split(".")
    if len(bits) != 3 or not all(b.isdigit() for b in bits):
        raise ValueError(f"not a MAJOR.MINOR.PATCH version: {version!r}")
    major, minor, patch = (int(b) for b in bits)
    if part == "major":
        return f"{major + 1}.0.0"
    if part == "minor":
        return f"{major}.{minor + 1}.0"
    if part == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ValueError(f"unknown part: {part!r}")
# %% [check]
assert bump("1.2.3", "major") == "2.0.0" and bump("1.2.3", "minor") == "1.3.0" and bump("1.2.3", "patch") == "1.2.4"
assert bump("0.9.9", "minor") == "0.10.0"
for bad in (("1.2", "patch"), ("1.2.x", "patch"), ("1.2.3", "huge"), ("", "patch"), ("1.2.3.4", "major")):
    try:
        bump(*bad)
        raise AssertionError(f"expected ValueError for {bad}")
    except ValueError:
        pass
# %% [task] Check before tagging
# Write `release_check(plugin_json, entry, existing_tags, dirty)` returning `(tag, errors)`. The tag is `<name>--v<version>` from `plugin_json`. Errors, in order: `"no version in plugin.json"` (and then the tag is `None`); when `entry` has a `version` that differs: `"version mismatch: plugin.json says <a> but marketplace says <b>"`;
# `"tag already exists: <tag>"` when the tag is in `existing_tags`; `"uncommitted changes: commit them first"` when `dirty` is true.
# %% [starter]
def release_check(plugin_json, entry, existing_tags, dirty):
    return (None, [])
# %% [hint]
# An entry without a version is allowed; only a differing one is an error.
# %% [solution]
def release_check(plugin_json, entry, existing_tags, dirty):
    v = plugin_json.get("version")
    if not v:
        return (None, ["no version in plugin.json"] + (["uncommitted changes: commit them first"] if dirty else []))
    tag = f"{plugin_json['name']}--v{v}"
    errors = []
    if entry.get("version") and entry["version"] != v:
        errors.append(f"version mismatch: plugin.json says {v} but marketplace says {entry['version']}")
    if tag in existing_tags:
        errors.append(f"tag already exists: {tag}")
    if dirty:
        errors.append("uncommitted changes: commit them first")
    return (tag, errors)
# %% [check]
assert release_check(plugin_json, entry, set(), False) == ("demo-tools--v0.1.0", [])
assert release_check(plugin_json, {"name": "demo-tools"}, set(), False) == ("demo-tools--v0.1.0", [])
t, e = release_check(plugin_json, dict(entry, version="0.2.0"), {"demo-tools--v0.1.0"}, True)
assert e == ["version mismatch: plugin.json says 0.1.0 but marketplace says 0.2.0", "tag already exists: demo-tools--v0.1.0", "uncommitted changes: commit them first"], e
assert release_check({"name": "x"}, {}, set(), False) == (None, ["no version in plugin.json"])
