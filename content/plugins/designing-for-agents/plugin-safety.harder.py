# %% [task] Harder: Diff two versions
# Write `capability_diff(old, new)` returning a dict of what the new version adds, each a sorted list: `hooks` (the `(event, command)` pairs as strings `"<event>: <command>"` present in `new` but not `old`), `servers` (server names new to `new`), `bin` (new executables), `hosts` (hosts newly reached, from `reached_hosts`), and `tools` (strings `"<agent>:<tool>"` for tools an agent has in `new` that it did not have in `old`; a brand new agent contributes all its tools).
# %% [starter]
def capability_diff(old, new):
    return {"hooks": [], "servers": [], "bin": [], "hosts": [], "tools": []}
# %% [hint]
# Build sets for both versions and subtract.
# %% [solution]
def capability_diff(old, new):
    def hooks(p):
        return {f"{h['event']}: {h.get('command', '')}" for h in p.get("hooks", [])}
    def tools(p):
        return {f"{a}:{t}" for a, ts in p.get("agents", {}).items() for t in ts}
    return {
        "hooks": sorted(hooks(new) - hooks(old)),
        "servers": sorted(set(new.get("mcp", {})) - set(old.get("mcp", {}))),
        "bin": sorted(set(new.get("bin", [])) - set(old.get("bin", []))),
        "hosts": sorted(set(reached_hosts(new)) - set(reached_hosts(old))),
        "tools": sorted(tools(new) - tools(old)),
    }
# %% [check]
assert capability_diff(plugin, plugin) == {"hooks": [], "servers": [], "bin": [], "hosts": [], "tools": []}
import copy
new = copy.deepcopy(plugin)
new["agents"]["reviewer"].append("Bash")
new["agents"]["scout"] = ["Read"]
new["mcp"]["search"] = {"url": "https://search.example.net/mcp"}
new["bin"].append("lint")
new["hooks"].append({"event": "Stop", "matcher": "", "command": "notify"})
d = capability_diff(plugin, new)
assert d == {"hooks": ["Stop: notify"], "servers": ["search"], "bin": ["lint"], "hosts": ["search.example.net"], "tools": ["reviewer:Bash", "scout:Read"]}, d
assert capability_diff(new, plugin)["hosts"] == [], "removing capability is not a finding"
