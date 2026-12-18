# %% [lab] 35 | Read a plugin
# %%
import json
manifest_text = json.dumps({"name": "demo-tools", "version": "0.1.0", "description": "Review helpers", "author": {"name": "Ada"}, "license": "MIT"})
files = [".claude-plugin/plugin.json", "skills/review/SKILL.md", "agents/reviewer.md", "hooks/hooks.json", "scripts/guard.sh", "README.md"]
print(json.loads(manifest_text)["name"])
# %% [task] Validate a manifest
# Write `parse_manifest(text)` returning `(manifest, errors, warnings)`. Invalid JSON returns `(None, ["invalid JSON"], [])` and a JSON value that is not an object returns `(None, ["manifest must be an object"], [])`.
# Errors, in this order: `"name: required"` when `name` is missing or not a non-empty string (then skip the other name checks); `"name: must be kebab-case"` unless it matches `^[a-z0-9]+(-[a-z0-9]+)*$`;
# `"name: reserved"` when it starts with `claude-`, `anthropic-`, `anthropics-` or `cc-plugin-`, equals `claude`, `anthropic`, `anthropics`, `claude-code` or `claude-mods`, or has `official` as one hyphen-separated part together with a `claude` or `anthropic` part;
# `"author: must be an object with a name"` when `author` is present but not a dict with a `name`; then for each of `skills`, `commands`, `agents`, `outputStyles`, `workflows` given as a string or a list of strings, one `"<field>: path must start with ./"` per field when any string does not start with `./`
# (a bare `"."` is allowed for `skills`). Warnings: one `"<key>: unknown field"` for each top-level key not in the known set `KNOWN` (provided in the lab), in the order they appear in the file; then `"version: missing"`, `"description: missing"`, `"author: missing"` for whichever of those are absent.
# %% [starter]
KNOWN = {"$schema", "name", "displayName", "version", "description", "author", "homepage", "repository", "license", "keywords", "metadata", "icon", "documentationUrl",
         "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl", "defaultEnabled", "engines", "dependencies", "network", "userConfig", "types", "channels", "skills",
         "commands", "agents", "hooks", "mcpServers", "lspServers", "outputStyles", "workflows", "experimental"}

def parse_manifest(text):
    return (None, [], [])
# %% [hint]
# Work in the order of the description. A path value can be a str or a list, so normalise it to a list first.
# %% [solution]
import re
KNOWN = {"$schema", "name", "displayName", "version", "description", "author", "homepage", "repository", "license", "keywords", "metadata", "icon", "documentationUrl",
         "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl", "defaultEnabled", "engines", "dependencies", "network", "userConfig", "types", "channels", "skills",
         "commands", "agents", "hooks", "mcpServers", "lspServers", "outputStyles", "workflows", "experimental"}

def parse_manifest(text):
    try:
        m = json.loads(text)
    except ValueError:
        return (None, ["invalid JSON"], [])
    if not isinstance(m, dict):
        return (None, ["manifest must be an object"], [])
    errors, warnings = [], []
    name = m.get("name")
    if not isinstance(name, str) or not name:
        errors.append("name: required")
    else:
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
            errors.append("name: must be kebab-case")
        parts = name.split("-")
        if (name.startswith(("claude-", "anthropic-", "anthropics-", "cc-plugin-"))
                or name in ("claude", "anthropic", "anthropics", "claude-code", "claude-mods")
                or ("official" in parts and ("claude" in parts or "anthropic" in parts))):
            errors.append("name: reserved")
    if "author" in m and not (isinstance(m["author"], dict) and m["author"].get("name")):
        errors.append("author: must be an object with a name")
    for field in ("skills", "commands", "agents", "outputStyles", "workflows"):
        v = m.get(field)
        paths = [v] if isinstance(v, str) else [p for p in v if isinstance(p, str)] if isinstance(v, list) else []
        if any(not (p.startswith("./") or (field == "skills" and p == ".")) for p in paths):
            errors.append(f"{field}: path must start with ./")
    warnings += [f"{k}: unknown field" for k in m if k not in KNOWN]
    warnings += [f"{k}: missing" for k in ("version", "description", "author") if k not in m]
    return (m, errors, warnings)
# %% [check]
m, e, w = parse_manifest(manifest_text)
assert m["name"] == "demo-tools" and e == [] and w == [], (e, w)
assert parse_manifest("{nope") == (None, ["invalid JSON"], [])
assert parse_manifest("[1]") == (None, ["manifest must be an object"], [])
assert parse_manifest("{}")[1] == ["name: required"] and parse_manifest("{}")[2] == ["version: missing", "description: missing", "author: missing"]
assert parse_manifest('{"name": "My Plugin"}')[1] == ["name: must be kebab-case"]
for bad in ("claude-helper", "anthropic-tools", "cc-plugin-x", "claude", "claude-code", "official-claude-kit"):
    assert "name: reserved" in parse_manifest(json.dumps({"name": bad}))[1], bad
assert parse_manifest('{"name": "claude"}')[1] == ["name: reserved"]
assert parse_manifest('{"name": "claudette"}')[1] == [], "only the listed prefixes are reserved"
r = parse_manifest(json.dumps({"name": "x", "author": "Ada", "skills": "skills", "agents": ["./agents", "other"], "commands": "./commands", "bogus": 1, "version": "1", "description": "d"}))
assert r[1] == ["author: must be an object with a name", "skills: path must start with ./", "agents: path must start with ./"], r[1]
assert r[2] == ["bogus: unknown field", "author: missing"] or r[2] == ["bogus: unknown field"], r[2]
assert parse_manifest(json.dumps({"name": "x", "skills": ".", "version": "1", "description": "d", "author": {"name": "a"}}))[1] == []
# %% [task] Take inventory
# Write `inventory(paths)` for a list of relative paths with forward slashes. Return a dict with these keys: `skills` (sorted names from `skills/<name>/SKILL.md`), `commands` (sorted stems of `commands/<x>.md`), `agents` (sorted stems of `agents/<x>.md`),
# `output_styles` (sorted stems of `output-styles/<x>.md`), `bin` (sorted file names directly in `bin/`), `hooks` (True when `hooks/hooks.json` exists), `mcp` (True when `.mcp.json` exists), `lsp` (True when `.lsp.json` exists) and `warnings`.
# Warnings, sorted by path: `"misplaced: <path>"` for every path under `.claude-plugin/` other than `plugin.json`, `marketplace.json` and image files (`.png`, `.jpg`, `.svg`, `.webp`) , and `"CLAUDE.md at the plugin root is not loaded"` (once) when a root `CLAUDE.md` exists.
# %% [starter]
def inventory(paths):
    return {"skills": [], "commands": [], "agents": [], "output_styles": [], "bin": [], "hooks": False, "mcp": False, "lsp": False, "warnings": []}
# %% [hint]
# Loop over the paths and split each on `/`.
# %% [solution]
def inventory(paths):
    inv = {"skills": [], "commands": [], "agents": [], "output_styles": [], "bin": [], "hooks": False, "mcp": False, "lsp": False, "warnings": []}
    warn = []
    for p in paths:
        parts = p.split("/")
        if len(parts) == 3 and parts[0] == "skills" and parts[2] == "SKILL.md":
            inv["skills"].append(parts[1])
        elif len(parts) == 2 and parts[0] == "commands" and parts[1].endswith(".md"):
            inv["commands"].append(parts[1][:-3])
        elif len(parts) == 2 and parts[0] == "agents" and parts[1].endswith(".md"):
            inv["agents"].append(parts[1][:-3])
        elif len(parts) == 2 and parts[0] == "output-styles" and parts[1].endswith(".md"):
            inv["output_styles"].append(parts[1][:-3])
        elif len(parts) == 2 and parts[0] == "bin":
            inv["bin"].append(parts[1])
        elif p == "hooks/hooks.json":
            inv["hooks"] = True
        elif p == ".mcp.json":
            inv["mcp"] = True
        elif p == ".lsp.json":
            inv["lsp"] = True
        elif parts[0] == ".claude-plugin" and p not in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json") \
                and not p.lower().endswith((".png", ".jpg", ".svg", ".webp")):
            warn.append((p, f"misplaced: {p}"))
        elif p == "CLAUDE.md":
            warn.append(("", "CLAUDE.md at the plugin root is not loaded"))
    for k in ("skills", "commands", "agents", "output_styles", "bin"):
        inv[k].sort()
    inv["warnings"] = [w for _, w in sorted(warn)]
    return inv
# %% [check]
inv = inventory(files)
assert inv == {"skills": ["review"], "commands": [], "agents": ["reviewer"], "output_styles": [], "bin": [], "hooks": True, "mcp": False, "lsp": False, "warnings": []}, inv
more = inventory(["skills/b/SKILL.md", "skills/a/SKILL.md", "skills/a/notes.md", "commands/deploy.md", "bin/tool", ".mcp.json", ".lsp.json", "output-styles/terse.md", "CLAUDE.md"])
assert more["skills"] == ["a", "b"] and more["commands"] == ["deploy"] and more["bin"] == ["tool"] and more["mcp"] and more["lsp"] and more["output_styles"] == ["terse"]
assert more["warnings"] == ["CLAUDE.md at the plugin root is not loaded"], more["warnings"]
wrong = inventory([".claude-plugin/plugin.json", ".claude-plugin/skills/x/SKILL.md", ".claude-plugin/hooks/hooks.json", ".claude-plugin/icon.png"])
assert wrong["skills"] == [] and wrong["hooks"] is False
assert wrong["warnings"] == ["misplaced: .claude-plugin/hooks/hooks.json", "misplaced: .claude-plugin/skills/x/SKILL.md"], wrong["warnings"]
