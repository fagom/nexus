# %% [task] Harder: delete without losing your yank
# Write `keys()` for the lines `keep`, `junk`, `target` with the cursor on line 1. Copy the line `keep`, delete the
# line `junk` **without** replacing what you copied, and paste `keep` below `target`. The result is
# `keep`, `target`, `keep`. At most 9 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# The black hole register `"_` discards text. `"_dd` deletes a line and leaves the default register alone.
# %% [solution]
def keys():
    return 'yyj"_ddp'
# %% [check]
import nexus_lab
t = nexus_lab.nvim("keep\njunk\ntarget\n")
t.keys(keys())
assert t.lines == ["keep", "target", "keep"], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 9, "Use at most 9 keys"
