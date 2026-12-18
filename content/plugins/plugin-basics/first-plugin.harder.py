# %% [task] Harder: Validate a hooks file
# Write `check_hooks_json(text)` returning a list of error strings. Invalid JSON: `["invalid JSON"]`. The top level must be an object with a `hooks` key: otherwise `["hooks.json must have a hooks key"]`.
# `hooks` must be an object mapping an event name to a list of groups; each group is an object whose `hooks` is a list of handlers; each handler needs a `type` that is one of `command`, `http`, `mcp_tool`, `prompt`, `agent`,
# and a `command` handler needs a `command` string. Report problems as `"<Event>[<i>]: <what>"` with these texts: `groups must be a list`, `group needs a hooks list`, `handler needs a valid type`, `command handler needs a command` (for a handler use `"<Event>[<i>].hooks[<j>]: <what>"`).
# %% [starter]
def check_hooks_json(text):
    return []
# %% [hint]
# Return early for the two top-level problems, then loop over events, groups and handlers with `enumerate`.
# %% [solution]
def check_hooks_json(text):
    try:
        data = json.loads(text)
    except ValueError:
        return ["invalid JSON"]
    if not isinstance(data, dict) or "hooks" not in data:
        return ["hooks.json must have a hooks key"]
    errors = []
    for event, groups in data["hooks"].items():
        if not isinstance(groups, list):
            errors.append(f"{event}: groups must be a list")
            continue
        for i, g in enumerate(groups):
            if not isinstance(g, dict) or not isinstance(g.get("hooks"), list):
                errors.append(f"{event}[{i}]: group needs a hooks list")
                continue
            for j, h in enumerate(g["hooks"]):
                where = f"{event}[{i}].hooks[{j}]"
                if not isinstance(h, dict) or h.get("type") not in ("command", "http", "mcp_tool", "prompt", "agent"):
                    errors.append(f"{where}: handler needs a valid type")
                elif h["type"] == "command" and not isinstance(h.get("command"), str):
                    errors.append(f"{where}: command handler needs a command")
    return errors
# %% [check]
assert check_hooks_json(json.dumps(hooks_file(settings))) == []
assert check_hooks_json("{") == ["invalid JSON"]
assert check_hooks_json(json.dumps(settings["hooks"])) == ["hooks.json must have a hooks key"], "the event map alone is not a hooks file"
assert check_hooks_json('{"hooks": {"Stop": {}}}') == ["Stop: groups must be a list"]
assert check_hooks_json('{"hooks": {"Stop": [{"matcher": "x"}]}}') == ["Stop[0]: group needs a hooks list"]
assert check_hooks_json('{"hooks": {"Stop": [{"hooks": [{"type": "shell"}, {"type": "command"}, {"type": "http", "url": "u"}]}]}}') == [
    "Stop[0].hooks[0]: handler needs a valid type", "Stop[0].hooks[1]: command handler needs a command"]
assert check_hooks_json('{"hooks": {}}') == []
