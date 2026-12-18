# %% [lab] 40 | Define a helper
# %%
agent = """---
name: code-reviewer
description: Reviews diffs for bugs. Use proactively after code changes.
tools: Read, Grep, Glob
---
You review code. Report real problems only.
"""
print(agent.splitlines()[1])
# %% [task] Parse a subagent file
# Write `parse_agent(text)`. Return `None` (the file is skipped) when the first line is not `---`, there is no closing `---`,
# `name` or `description` is missing, or `name` starts with `-`, contains `:` or is longer than 256 characters.
# Otherwise return a dict: `name`, `description`, `tools` (a list from the comma-separated field, or `None` when the field is
# absent), `model` (the field or `None`) and `prompt` (the body after the front matter, stripped).
# %% [starter]
def parse_agent(text):
    return None
# %% [hint]
# Split each front matter line once on the first `:`. A name such as `a:b` keeps its colon in the value, so you can test for it.
# %% [solution]
def parse_agent(text):
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return None
    meta = {}
    for line in lines[1:end]:
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    name, desc = meta.get("name"), meta.get("description")
    if not name or not desc or name.startswith("-") or ":" in name or len(name) > 256:
        return None
    tools = [t.strip() for t in meta["tools"].split(",") if t.strip()] if "tools" in meta else None
    return {"name": name, "description": desc, "tools": tools, "model": meta.get("model"),
            "prompt": "\n".join(lines[end + 1:]).strip()}
# %% [check]
a = parse_agent(agent)
assert a == {"name": "code-reviewer", "description": "Reviews diffs for bugs. Use proactively after code changes.",
             "tools": ["Read", "Grep", "Glob"], "model": None, "prompt": "You review code. Report real problems only."}, a
assert parse_agent("---\nname: x\ndescription: d\nmodel: sonnet\n---\nbody")["tools"] is None
assert parse_agent("---\nname: x\ndescription: d\nmodel: sonnet\n---\nbody")["model"] == "sonnet"
assert parse_agent("---\nname: x\n---\nbody") is None, "description is required"
assert parse_agent("---\ndescription: d\n---\nbody") is None, "name is required"
assert parse_agent("---\nname: a:b\ndescription: d\n---\nbody") is None
assert parse_agent("---\nname: -x\ndescription: d\n---\nbody") is None
assert parse_agent("---\nname: " + "n" * 257 + "\ndescription: d\n---\nbody") is None
assert parse_agent("notes\n---\nname: x\ndescription: d\n---\nbody") is None
# %% [task] Which model runs
# Write `resolve_model(call_model, agent_model, env_model, main_model)`. Use the first that applies: the model passed with this call;
# the definition's model (the word `inherit` means the main model); the environment variable's model; the main model.
# Any of the first three may be `None`.
# %% [starter]
def resolve_model(call_model, agent_model, env_model, main_model):
    return main_model
# %% [hint]
# Check the arguments in order. `inherit` is a value, so it stops the search and returns `main_model`.
# %% [solution]
def resolve_model(call_model, agent_model, env_model, main_model):
    if call_model:
        return call_model
    if agent_model:
        return main_model if agent_model == "inherit" else agent_model
    if env_model:
        return env_model
    return main_model
# %% [check]
assert resolve_model("haiku", "sonnet", "opus", "main") == "haiku"
assert resolve_model(None, "sonnet", "opus", "main") == "sonnet"
assert resolve_model(None, "inherit", "opus", "main") == "main", "inherit stops the search"
assert resolve_model(None, None, "opus", "main") == "opus"
assert resolve_model(None, None, None, "main") == "main"
