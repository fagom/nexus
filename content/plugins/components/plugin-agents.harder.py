# %% [task] Harder: Effective tools
# Write `effective_tools(meta, available)` returning `(allowed, unknown)`. With no `tools` key, the agent inherits everything: `(list(available), [])`. With one, `allowed` is its tools that are in `available`, in the agent's order without duplicates, and `unknown` is the rest, in order without duplicates.
# %% [starter]
def effective_tools(meta, available):
    return (list(available), [])
# %% [hint]
# Keep a `seen` set so duplicates drop out.
# %% [solution]
def effective_tools(meta, available):
    if "tools" not in meta:
        return (list(available), [])
    allowed, unknown, seen = [], [], set()
    for t in meta["tools"]:
        if t in seen:
            continue
        seen.add(t)
        (allowed if t in available else unknown).append(t)
    return (allowed, unknown)
# %% [check]
m, _ = parse_frontmatter(agent_text)
assert effective_tools(m, available) == (["Read", "Grep"], ["Shell"]), effective_tools(m, available)
assert effective_tools({}, available) == (available, [])
assert effective_tools({"tools": ["Edit", "Edit", "Nope", "Nope", "Read"]}, available) == (["Edit", "Read"], ["Nope"])
assert effective_tools({"tools": []}, available) == ([], [])
