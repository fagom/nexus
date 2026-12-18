# %% [task] Harder: Which hooks run
# Write `matcher_matches(matcher, tool)`. `None`, an empty string or `*` match every tool. A matcher made only of letters, digits,
# `_`, `-`, spaces, `,` and `|` is an exact tool name, or a list of names separated by `|` or `,`. Anything else is an unanchored
# regular expression (use `re.search`).
# %% [starter]
def matcher_matches(matcher, tool):
    return False
# %% [hint]
# `re.fullmatch(r"[A-Za-z0-9_\- ,|]+", matcher)` tells the two kinds apart.
# %% [solution]
import re

def matcher_matches(matcher, tool):
    if matcher in (None, "", "*"):
        return True
    if re.fullmatch(r"[A-Za-z0-9_\- ,|]+", matcher):
        return tool in [p.strip() for p in re.split(r"[|,]", matcher)]
    return re.search(matcher, tool) is not None
# %% [check]
assert matcher_matches(None, "Bash") and matcher_matches("", "Edit") and matcher_matches("*", "Read")
assert matcher_matches("Bash", "Bash") and not matcher_matches("Bash", "BashOutput")
assert matcher_matches("Edit|Write", "Write") and not matcher_matches("Edit|Write", "Read")
assert matcher_matches("Edit, Write", "Edit")
assert matcher_matches("mcp__github__.*", "mcp__github__create_issue")
assert not matcher_matches("mcp__github__.*", "mcp__slack__post")
assert matcher_matches("^Notebook", "NotebookEdit") and not matcher_matches("^Notebook", "MyNotebook")
