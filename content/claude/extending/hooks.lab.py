# %% [lab] 40 | Hooks as decisions
# %%
import json
event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "rm -rf build"}}
print(json.dumps(event))
# %% [task] Read a hook's answer
# Write `hook_outcome(exit_code, stdout, stderr, on_failure="continue")` for a PreToolUse hook. Return `(outcome, reason)`.
# STDOUT counts as JSON only when the whole text is one JSON object; the decision is then in
# `hookSpecificOutput.permissionDecision` with an optional `permissionDecisionReason`. Exit 2 returns `("block", reason)` where the reason
# is the JSON reason if there is one, else the stripped stderr (even if the JSON says allow). Exit 0 returns `("block", reason)` for `deny`,
# `("ask", reason)` for `ask`, `("defer", reason)` for `defer`, and `("proceed", "")` otherwise. Any other exit code is a non-blocking
# error: `("proceed", "")`, unless `on_failure` is `"block"`, which returns `("block", "hook failed")`.
# %% [starter]
def hook_outcome(exit_code, stdout, stderr, on_failure="continue"):
    return ("proceed", "")
# %% [hint]
# `json.loads` raises ValueError on empty or mixed text; check `isinstance(obj, dict)`.
# %% [solution]
import json

def hook_outcome(exit_code, stdout, stderr, on_failure="continue"):
    data = {}
    try:
        obj = json.loads(stdout)
        if isinstance(obj, dict):
            data = obj.get("hookSpecificOutput") or {}
    except ValueError:
        pass
    reason = data.get("permissionDecisionReason", "")
    if exit_code == 2:
        return ("block", reason or stderr.strip())
    if exit_code != 0:
        return ("block", "hook failed") if on_failure == "block" else ("proceed", "")
    decision = data.get("permissionDecision")
    if decision == "deny":
        return ("block", reason)
    if decision in ("ask", "defer"):
        return (decision, reason)
    return ("proceed", "")
# %% [check]
assert hook_outcome(0, "", "") == ("proceed", "")
assert hook_outcome(2, "", "no rm -rf here\n") == ("block", "no rm -rf here")
assert hook_outcome(2, '{"hookSpecificOutput": {"permissionDecision": "allow"}}', "stderr text") == ("block", "stderr text"), "exit 2 still blocks"
assert hook_outcome(2, '{"hookSpecificOutput": {"permissionDecisionReason": "policy"}}', "x") == ("block", "policy")
deny = '{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "protected path"}}'
assert hook_outcome(0, deny, "") == ("block", "protected path")
assert hook_outcome(0, '{"hookSpecificOutput": {"permissionDecision": "ask", "permissionDecisionReason": "sure?"}}', "") == ("ask", "sure?")
assert hook_outcome(0, '{"hookSpecificOutput": {"permissionDecision": "defer"}}', "") == ("defer", "")
assert hook_outcome(0, "note: " + deny, "") == ("proceed", ""), "Text around the JSON means it is not JSON"
assert hook_outcome(1, "", "oops") == ("proceed", ""), "Other codes do not block by default"
assert hook_outcome(1, "", "oops", on_failure="block") == ("block", "hook failed")
# %% [task] Several hooks, one answer
# Write `combine(decisions)`. `decisions` is a list of `"allow"`, `"ask"`, `"defer"` or `"deny"` from several hooks.
# Return the one that wins: `deny`, then `defer`, then `ask`, then `allow`. An empty list returns `"allow"`.
# %% [starter]
def combine(decisions):
    return "allow"
# %% [hint]
# Loop over `("deny", "defer", "ask", "allow")` and return the first one present.
# %% [solution]
def combine(decisions):
    for d in ("deny", "defer", "ask", "allow"):
        if d in decisions:
            return d
    return "allow"
# %% [check]
assert combine(["allow", "allow"]) == "allow"
assert combine(["allow", "ask"]) == "ask"
assert combine(["ask", "defer", "allow"]) == "defer"
assert combine(["allow", "deny", "ask", "defer"]) == "deny"
assert combine([]) == "allow"
