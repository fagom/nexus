# %% [task] Harder: Merge hook sources
# Write `merge_hooks(a, b)` for two hooks files of the form `{"hooks": {event: [groups]}}`. Return a new file whose events are the union, and for an event in both, `a`'s groups followed by `b`'s. Neither input may change, and a missing or empty `hooks` counts as no events.
# %% [starter]
def merge_hooks(a, b):
    return {"hooks": {}}
# %% [hint]
# `copy.deepcopy` the pieces you take, then extend.
# %% [solution]
import copy

def merge_hooks(a, b):
    out = {}
    for src in (a, b):
        for event, groups in (src.get("hooks") or {}).items():
            out.setdefault(event, []).extend(copy.deepcopy(groups))
    return {"hooks": out}
# %% [check]
a = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "a"}]}]}}
b = {"hooks": {"PreToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "b"}]}], "Stop": [{"hooks": [{"type": "command", "command": "c"}]}]}}
snapshot = json.dumps([a, b], sort_keys=True)
m = merge_hooks(a, b)
assert [g["matcher"] for g in m["hooks"]["PreToolUse"]] == ["Bash", "Edit"] and list(m["hooks"]) == ["PreToolUse", "Stop"], m
assert json.dumps([a, b], sort_keys=True) == snapshot, "inputs must not change"
assert merge_hooks({}, {}) == {"hooks": {}} and merge_hooks(a, {}) == a
m["hooks"]["Stop"][0]["hooks"][0]["command"] = "changed"
assert b["hooks"]["Stop"][0]["hooks"][0]["command"] == "c", "result must not share structure with inputs"
