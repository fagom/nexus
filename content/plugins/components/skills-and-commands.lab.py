# %% [lab] 40 | Skills and commands
# %%
good_skill = """---
name: review
description: Review a diff for real bugs. Use when asked to review changes or a pull request.
---
Read the diff and report problems."""
bad_skill = """---
name: Reviewer
description: Reviews.
---
x"""
manifest = {"name": "deploy-tools", "commands": {"about": {"content": "Say hi", "description": "About"}, "ship": {"source": "./commands/ship.md"},
            "both": {"source": "./a.md", "content": "x"}, "bad": {"source": "commands/x.md"}, "gone": {"source": "./nope.md"}}}
files = {"commands/ship.md", "a.md"}
print(list(manifest["commands"]))
# %% [task] Lint a skill
# Write `parse_frontmatter(text)` returning `(meta, body)`: when the text starts with `---` on its own line and has a closing `---` line, `meta` is a dict of the `key: value` lines (value stripped; `true`/`false` become booleans; `[a, b]` becomes a list of stripped strings) and `body` is the rest, stripped. Otherwise `({}, text)`.
# Then write `lint_skill(text, folder)` returning a list of findings, in this order: if there is no front matter, return `["front matter: missing"]` alone; `"name: does not match folder"` when `name` is present and differs from `folder`; `"description: missing"` when absent or blank; when present, `"description: too long"` over 300 characters and `"description: say when to use it"` when it has no `use when` (any case).
# %% [starter]
def parse_frontmatter(text):
    return ({}, text)

def lint_skill(text, folder):
    return []
# %% [hint]
# Split on lines. The opening marker is the first line; the closing one is the next line equal to `---`.
# %% [solution]
def parse_frontmatter(text):
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return ({}, text)
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            break
    else:
        return ({}, text)
    meta = {}
    for line in lines[1:end]:
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if v in ("true", "false"):
            v = v == "true"
        elif v.startswith("[") and v.endswith("]"):
            v = [x.strip() for x in v[1:-1].split(",") if x.strip()]
        meta[k.strip()] = v
    return (meta, "\n".join(lines[end + 1:]).strip())

def lint_skill(text, folder):
    meta, _ = parse_frontmatter(text)
    if not meta:
        return ["front matter: missing"]
    out = []
    if "name" in meta and meta["name"] != folder:
        out.append("name: does not match folder")
    desc = meta.get("description")
    if not isinstance(desc, str) or not desc.strip():
        out.append("description: missing")
    else:
        if len(desc) > 300:
            out.append("description: too long")
        if "use when" not in desc.lower():
            out.append("description: say when to use it")
    return out
# %% [check]
m, b = parse_frontmatter(good_skill)
assert m == {"name": "review", "description": "Review a diff for real bugs. Use when asked to review changes or a pull request."} and b == "Read the diff and report problems.", (m, b)
assert parse_frontmatter("no front matter") == ({}, "no front matter") and parse_frontmatter("---\na: 1\nno close") == ({}, "---\na: 1\nno close")
assert parse_frontmatter("---\ntools: [Read, Grep]\nflag: true\n---\nbody")[0] == {"tools": ["Read", "Grep"], "flag": True}
assert lint_skill(good_skill, "review") == []
assert lint_skill(bad_skill, "review") == ["name: does not match folder", "description: say when to use it"], lint_skill(bad_skill, "review")
assert lint_skill("hello", "x") == ["front matter: missing"]
assert lint_skill("---\nname: x\n---\nbody", "x") == ["description: missing"]
assert "description: too long" in lint_skill("---\ndescription: " + "Use when " + "a" * 300 + "\n---\n", "x")
# %% [task] Commands from the manifest
# Write `commands_from_manifest(manifest, files)` returning `(names, errors)`. Walk `manifest["commands"]` (a dict) in order. An entry needs exactly one of `source` or `content`, otherwise the error `"<key>: needs exactly one of source or content"`. A `source` must start with `./` (`"<key>: path must start with ./"`)
# and, with the `./` removed, be in the set `files` (`"<key>: source not found"`). Valid entries add `/<plugin>:<key>` to `names`. When the manifest has no `commands`, return `([], [])`.
# %% [starter]
def commands_from_manifest(manifest, files):
    return ([], [])
# %% [hint]
# Count how many of the two keys are present first, then check the path.
# %% [solution]
def commands_from_manifest(manifest, files):
    names, errors = [], []
    for key, entry in (manifest.get("commands") or {}).items():
        has = [k for k in ("source", "content") if k in entry]
        if len(has) != 1:
            errors.append(f"{key}: needs exactly one of source or content")
        elif has[0] == "source":
            src = entry["source"]
            if not src.startswith("./"):
                errors.append(f"{key}: path must start with ./")
            elif src[2:] not in files:
                errors.append(f"{key}: source not found")
            else:
                names.append(f"/{manifest['name']}:{key}")
        else:
            names.append(f"/{manifest['name']}:{key}")
    return (names, errors)
# %% [check]
names, errors = commands_from_manifest(manifest, files)
assert names == ["/deploy-tools:about", "/deploy-tools:ship"], names
assert errors == ["both: needs exactly one of source or content", "bad: path must start with ./", "gone: source not found"], errors
assert commands_from_manifest({"name": "x"}, set()) == ([], [])
assert commands_from_manifest({"name": "x", "commands": {"a": {}}}, set()) == ([], ["a: needs exactly one of source or content"])
