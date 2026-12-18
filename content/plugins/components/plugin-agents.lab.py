# %% [lab] 40 | Plugin agents
# %%
agent_text = """---
name: reviewer
description: Independent reviewer. Use proactively after code changes.
tools: [Read, Grep, Shell]
permissionMode: bypassPermissions
hooks: x
---
You review code."""
available = ["Read", "Grep", "Glob", "Edit", "Write", "Bash"]
print(len(agent_text))
# %% [task] Parse front matter
# Write `parse_frontmatter(text)` returning `(meta, body)`: when the first line is `---` and a later line is `---`, `meta` holds the `key: value` lines (value stripped; `true`/`false` become booleans; `[a, b]` or `a, b` for the key `tools` become lists of stripped strings) and `body` is the rest stripped. Otherwise `({}, text)`.
# %% [starter]
def parse_frontmatter(text):
    return ({}, text)
# %% [hint]
# Find the closing marker, then split each line once on the first colon.
# %% [solution]
def parse_frontmatter(text):
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return ({}, text)
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return ({}, text)
    meta = {}
    for line in lines[1:end]:
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.strip()
        if v in ("true", "false"):
            v = v == "true"
        elif v.startswith("[") and v.endswith("]"):
            v = [x.strip() for x in v[1:-1].split(",") if x.strip()]
        elif k == "tools":
            v = [x.strip() for x in v.split(",") if x.strip()]
        meta[k] = v
    return (meta, "\n".join(lines[end + 1:]).strip())
# %% [check]
m, b = parse_frontmatter(agent_text)
assert m["name"] == "reviewer" and m["tools"] == ["Read", "Grep", "Shell"] and b == "You review code.", (m, b)
assert parse_frontmatter("---\ntools: Read, Grep\n---\nx")[0] == {"tools": ["Read", "Grep"]}
assert parse_frontmatter("---\nflag: false\n---\n")[0] == {"flag": False}
assert parse_frontmatter("plain") == ({}, "plain") and parse_frontmatter("---\nname: x")[0] == {}
# %% [task] Lint a plugin agent
# Write `lint_agent(text, plugin)` returning `{"id": ..., "ignored": [...], "warnings": [...]}`. `id` is `<plugin>:<name>` (empty string when there is no name). `ignored` lists the fields present among `permissionMode`, `hooks`, `mcpServers`, `initialPrompt`, in that order.
# `warnings`, in order: `"name: missing"`, `"description: missing"` (absent or blank), `"body: empty"` (no instructions after the front matter), and one `"<field>: ignored in plugins"` per ignored field.
# %% [starter]
def lint_agent(text, plugin):
    return {"id": "", "ignored": [], "warnings": []}
# %% [hint]
# Use `parse_frontmatter` from the previous task.
# %% [solution]
IGNORED = ("permissionMode", "hooks", "mcpServers", "initialPrompt")

def lint_agent(text, plugin):
    meta, body = parse_frontmatter(text)
    name = meta.get("name") or ""
    ignored = [f for f in IGNORED if f in meta]
    warnings = []
    if not name:
        warnings.append("name: missing")
    if not str(meta.get("description", "")).strip():
        warnings.append("description: missing")
    if not body:
        warnings.append("body: empty")
    warnings += [f"{f}: ignored in plugins" for f in ignored]
    return {"id": f"{plugin}:{name}" if name else "", "ignored": ignored, "warnings": warnings}
# %% [check]
r = lint_agent(agent_text, "deploy-tools")
assert r == {"id": "deploy-tools:reviewer", "ignored": ["permissionMode", "hooks"], "warnings": ["permissionMode: ignored in plugins", "hooks: ignored in plugins"]}, r
r2 = lint_agent("---\ndescription: \n---\n", "p")
assert r2 == {"id": "", "ignored": [], "warnings": ["name: missing", "description: missing", "body: empty"]}, r2
assert lint_agent("---\nname: a\ndescription: d\nmcpServers: x\ninitialPrompt: y\n---\nbody", "p")["ignored"] == ["mcpServers", "initialPrompt"]
