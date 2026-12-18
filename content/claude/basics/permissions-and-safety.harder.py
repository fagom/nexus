# %% [task] Harder: What a mode does
# Write `mode_decision(mode, kind, in_workdir)`. `mode` is `default`, `acceptEdits`, `dontAsk` or `bypassPermissions`.
# `kind` is `read`, `edit`, `fs_command` (mkdir, touch, mv, cp), `shell` or `network`. `in_workdir` says whether the target is in the
# working directory. Return `"allow"`, `"ask"` or `"deny"`. Reads are allowed in every mode. `default` asks for everything else.
# `acceptEdits` allows `edit` and `fs_command` inside the working directory and asks for the rest. `dontAsk` turns what
# `default` would ask into `"deny"`. `bypassPermissions` allows everything.
# %% [starter]
def mode_decision(mode, kind, in_workdir):
    return "ask"
# %% [hint]
# Work out the `default` answer first, then derive the others from it.
# %% [solution]
def mode_decision(mode, kind, in_workdir):
    if mode == "bypassPermissions" or kind == "read":
        return "allow"
    if mode == "acceptEdits" and kind in ("edit", "fs_command") and in_workdir:
        return "allow"
    return "deny" if mode == "dontAsk" else "ask"
# %% [check]
kinds = ["read", "edit", "fs_command", "shell", "network"]
assert [mode_decision("default", k, True) for k in kinds] == ["allow", "ask", "ask", "ask", "ask"]
assert [mode_decision("acceptEdits", k, True) for k in kinds] == ["allow", "allow", "allow", "ask", "ask"]
assert mode_decision("acceptEdits", "edit", False) == "ask", "Only the working directory is covered"
assert [mode_decision("dontAsk", k, True) for k in kinds] == ["allow", "deny", "deny", "deny", "deny"]
assert [mode_decision("bypassPermissions", k, False) for k in kinds] == ["allow"] * 5
