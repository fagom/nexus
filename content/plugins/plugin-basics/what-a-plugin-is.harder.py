# %% [task] Harder: Names users will type
# Write `qualified_names(name, inv)` returning a dict with `skills` (each as `/<name>:<skill>`), `commands` (each as `/<name>:<command>`) and `agents` (each as `<name>:<agent>`, no slash), keeping the order of `inv`.
# %% [starter]
def qualified_names(name, inv):
    return {"skills": [], "commands": [], "agents": []}
# %% [hint]
# A list comprehension per kind.
# %% [solution]
def qualified_names(name, inv):
    return {"skills": [f"/{name}:{s}" for s in inv["skills"]],
            "commands": [f"/{name}:{c}" for c in inv["commands"]],
            "agents": [f"{name}:{a}" for a in inv["agents"]]}
# %% [check]
q = qualified_names("deploy-tools", {"skills": ["review", "ship"], "commands": ["about"], "agents": ["reviewer"]})
assert q == {"skills": ["/deploy-tools:review", "/deploy-tools:ship"], "commands": ["/deploy-tools:about"], "agents": ["deploy-tools:reviewer"]}, q
other = qualified_names("team-kit", {"skills": ["review"], "commands": [], "agents": []})
assert other["skills"] != q["skills"][:1], "two plugins can both have a review skill"
