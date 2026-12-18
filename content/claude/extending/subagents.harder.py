# %% [task] Harder: Narrow the tools
# Write `effective_tools(inherited, tools, disallowed)`. `inherited` is the list of tools available. First remove everything matching
# `disallowed` (a list of names, where `*` matches any characters, as in `mcp__github__*`). Then, if `tools` is not `None`, keep only
# what matches `tools` (same wildcard rule). Return the remaining tools in the order of `inherited`.
# %% [starter]
def effective_tools(inherited, tools, disallowed):
    return inherited
# %% [hint]
# `fnmatch.fnmatchcase(tool, pattern)` does the wildcard match.
# %% [solution]
import fnmatch

def effective_tools(inherited, tools, disallowed):
    ok = lambda t, pats: any(fnmatch.fnmatchcase(t, p) for p in pats)
    left = [t for t in inherited if not ok(t, disallowed)]
    return left if tools is None else [t for t in left if ok(t, tools)]
# %% [check]
all_tools = ["Read", "Edit", "Bash", "mcp__github__create_issue", "mcp__github__list_prs", "mcp__slack__post"]
assert effective_tools(all_tools, None, []) == all_tools
assert effective_tools(all_tools, ["Read", "mcp__github__*"], ["mcp__github__list_prs"]) == ["Read", "mcp__github__create_issue"]
assert effective_tools(all_tools, None, ["Edit", "Bash", "mcp__*"]) == ["Read"]
assert effective_tools(all_tools, ["Bash"], ["Bash"]) == [], "disallowed is applied first"
