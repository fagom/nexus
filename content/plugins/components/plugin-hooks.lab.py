# %% [lab] 40 | Hook logic as functions
# %%
import json, re
bash = lambda cmd: {"tool_name": "Bash", "tool_input": {"command": cmd}}
print(bash("ls"))
# %% [task] Matchers
# Write `matches(matcher, tool)`. An empty matcher or `"*"` matches every tool. Otherwise the matcher is a regular expression that must match the whole tool name (`re.fullmatch`), so `Edit|Write` matches `Edit` and `Write` but not `MultiEdit`, and `mcp__.*` matches any tool whose name starts `mcp__`.
# %% [starter]
def matches(matcher, tool):
    return False
# %% [hint]
# Handle the two special values first.
# %% [solution]
def matches(matcher, tool):
    if matcher in ("", "*"):
        return True
    return re.fullmatch(matcher, tool) is not None
# %% [check]
assert matches("", "Bash") and matches("*", "Anything")
assert matches("Edit|Write", "Edit") and matches("Edit|Write", "Write") and not matches("Edit|Write", "MultiEdit")
assert matches("mcp__.*", "mcp__github__get_file") and not matches("mcp__.*", "Bash")
assert matches("Bash", "Bash") and not matches("Bash", "bash")
# %% [task] A guard
# Write `guard(event)` returning `(exit_code, stderr)`. For anything but a Bash tool call with a string `command`, return `(0, "")` (fail open on malformed events too). For Bash: a recursive forced delete (`rm` with flags containing both `r` and `f`, in either order, such as `-rf`, `-fr` or `-Rf`) whose target starts with `/`, `~` or `$HOME`
# returns `(2, "blocked: recursive delete outside the project")`; a `git push` with `--force` or `-f` (but not `--force-with-lease`) returns `(2, "blocked: use --force-with-lease")`; everything else is `(0, "")`.
# %% [starter]
def guard(event):
    return (0, "")
# %% [hint]
# Two regular expressions, one per rule. Flags can be several letters after one dash.
# %% [solution]
RM = re.compile(r"\brm\s+(?:-\w*\s+)*-(?=\w*[rR])(?=\w*f)\w+\s+(?:-\w+\s+)*(?:/|~|\$HOME)")
PUSH = re.compile(r"\bgit\s+push\b(?=.*(?:\s--force(?!-)|\s-f\b))")

def guard(event):
    try:
        if event["tool_name"] != "Bash":
            return (0, "")
        cmd = event["tool_input"]["command"]
    except (KeyError, TypeError):
        return (0, "")
    if not isinstance(cmd, str):
        return (0, "")
    if RM.search(cmd):
        return (2, "blocked: recursive delete outside the project")
    if PUSH.search(cmd):
        return (2, "blocked: use --force-with-lease")
    return (0, "")
# %% [check]
assert guard(bash("ls -la")) == (0, "")
assert guard(bash("rm -rf /")) == (2, "blocked: recursive delete outside the project")
assert guard(bash("rm -fr ~/projects")) == (2, "blocked: recursive delete outside the project")
assert guard(bash("rm -Rf $HOME/x")) == (2, "blocked: recursive delete outside the project")
assert guard(bash("rm -rf build")) == (0, ""), "inside the project is fine"
assert guard(bash("rm -r /tmp/x")) == (0, ""), "needs force as well"
assert guard(bash("git push --force origin main")) == (2, "blocked: use --force-with-lease")
assert guard(bash("git push -f")) == (2, "blocked: use --force-with-lease")
assert guard(bash("git push --force-with-lease")) == (0, "")
assert guard(bash("git push origin main")) == (0, "")
assert guard({"tool_name": "Read", "tool_input": {"file_path": "/etc/passwd"}}) == (0, "")
assert guard({}) == (0, "") and guard({"tool_name": "Bash", "tool_input": {"command": 5}}) == (0, "")
