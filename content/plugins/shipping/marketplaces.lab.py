# %% [lab] 40 | A marketplace
# %%
import json
market = {"name": "team-market", "owner": {"name": "Team"}, "plugins": [
    {"name": "demo-tools", "source": "./plugins/demo-tools"},
    {"name": "lint-kit", "source": {"source": "github", "repo": "acme/lint-kit"}},
    {"name": "mono", "source": {"source": "git-subdir", "url": "acme/monorepo", "path": "tools/mono"}}]}
dirs = {"plugins/demo-tools"}
print([p["name"] for p in market["plugins"]])
# %% [task] Validate a marketplace
# Write `validate_marketplace(data, dirs)` returning `(errors, warnings)`. Errors, in this order: `"name: required"`, `"owner: required"` (a dict with a `name`), `"plugins: required"` (a list). Then for each plugin `i`: `"plugins[i].name: required"`, `"plugins[i].source: required"`; and for a string source `"plugins[i].source: path must start with ./"` when it does not,
# or `"plugins[i].source: path contains .."` when it has a `..` segment (check `..` first). Warnings: `"plugins[i].source: directory not found"` for a valid relative source whose path (without `./`) is not in `dirs`; `"plugins[i].name: duplicate"` for a name already seen; and `"description: missing"` (once, last) when the marketplace has no `description`.
# %% [starter]
def validate_marketplace(data, dirs):
    return ([], [])
# %% [hint]
# Keep a `seen` set of names. Decide the source checks only when the source is a string.
# %% [solution]
def validate_marketplace(data, dirs):
    errors, warnings = [], []
    if not data.get("name"):
        errors.append("name: required")
    owner = data.get("owner")
    if not (isinstance(owner, dict) and owner.get("name")):
        errors.append("owner: required")
    plugins = data.get("plugins")
    if not isinstance(plugins, list):
        errors.append("plugins: required")
        plugins = []
    seen = set()
    for i, p in enumerate(plugins):
        if not p.get("name"):
            errors.append(f"plugins[{i}].name: required")
        src = p.get("source")
        if not src:
            errors.append(f"plugins[{i}].source: required")
        elif isinstance(src, str):
            if ".." in src.split("/"):
                errors.append(f"plugins[{i}].source: path contains ..")
            elif not src.startswith("./"):
                errors.append(f"plugins[{i}].source: path must start with ./")
            elif src[2:] not in dirs:
                warnings.append(f"plugins[{i}].source: directory not found")
        n = p.get("name")
        if n:
            if n in seen:
                warnings.append(f"plugins[{i}].name: duplicate")
            seen.add(n)
    if "description" not in data:
        warnings.append("description: missing")
    return (errors, warnings)
# %% [check]
e, w = validate_marketplace(market, dirs)
assert e == [] and w == ["description: missing"], (e, w)
bad = {"owner": {}, "plugins": [{"name": "a", "source": "../outside"}, {"source": "x"}, {"name": "a", "source": "./plugins/gone"}, {"name": "b"}], "description": "d"}
e, w = validate_marketplace(bad, dirs)
assert e == ["name: required", "owner: required", "plugins[0].source: path contains ..", "plugins[1].name: required", "plugins[1].source: path must start with ./", "plugins[3].source: required"], e
assert w == ["plugins[2].source: directory not found", "plugins[2].name: duplicate"], w
assert validate_marketplace({"name": "n", "owner": {"name": "o"}, "plugins": "x", "description": "d"}, set()) == (["plugins: required"], [])
# %% [task] Read a source
# Write `describe_source(source)` returning `(kind, detail)`. A string is `("relative", path)`. A dict has a `source` key: `github` needs `repo` (`("github", repo)`); `git-subdir` needs `url` and `path` (`("git-subdir", "<url>:<path>")`); `url` needs `url`; `archive` needs `url`; `npm` needs `package` (`("npm", package)`); `command` needs `command`.
# Raise `ValueError` for an unknown kind, or `ValueError("<kind>: missing <field>")` when a needed field is absent.
# %% [starter]
def describe_source(source):
    return ("relative", source)
# %% [hint]
# A table from kind to the fields it needs.
# %% [solution]
NEEDS = {"github": ["repo"], "git-subdir": ["url", "path"], "url": ["url"], "archive": ["url"], "npm": ["package"], "command": ["command"]}

def describe_source(source):
    if isinstance(source, str):
        return ("relative", source)
    kind = source.get("source")
    if kind not in NEEDS:
        raise ValueError(f"unknown source kind: {kind!r}")
    for field in NEEDS[kind]:
        if field not in source:
            raise ValueError(f"{kind}: missing {field}")
    return (kind, ":".join(source[f] for f in NEEDS[kind]))
# %% [check]
assert describe_source("./plugins/x") == ("relative", "./plugins/x")
assert describe_source(market["plugins"][1]["source"]) == ("github", "acme/lint-kit")
assert describe_source(market["plugins"][2]["source"]) == ("git-subdir", "acme/monorepo:tools/mono")
assert describe_source({"source": "archive", "url": "https://x.dev/p.zip"}) == ("archive", "https://x.dev/p.zip")
assert describe_source({"source": "npm", "package": "@acme/plug"}) == ("npm", "@acme/plug")
for bad_src, msg in (({"source": "git-subdir", "url": "a/b"}, "git-subdir: missing path"), ({"source": "ftp"}, None), ({}, None)):
    try:
        describe_source(bad_src)
        raise AssertionError("expected ValueError")
    except ValueError as e:
        if msg:
            assert str(e) == msg, e
