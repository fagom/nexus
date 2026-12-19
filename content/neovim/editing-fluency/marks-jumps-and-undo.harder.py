# %% [task] Harder: return to an older edit
# Write `keys()` for four lines, `alpha`, `b`, `c`, `omega`, cursor on line 1. Append `!` to line 1. Go to the last line
# and delete its last character (the cursor keeps its column, so `x` does it). Then jump back with the **change list** to the **first** edit, and append `?`
# there. The result is `alpha!?` on line 1 and `omeg` on line 4.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `g;` moves to the most recent change position; press it again to go one change further back.
# %% [solution]
def keys():
    return "A!<Esc>Gxg;g;A?<Esc>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("alpha\nb\nc\nomega\n")
t.keys(keys())
assert t.lines == ["alpha!?", "b", "c", "omeg"], f"Got {t.lines}"
