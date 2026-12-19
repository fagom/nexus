# %% [task] Harder: comment out three lines
# Write `keys()` for the three lines `alpha`, `beta`, `gamma` with the cursor at the start of line 1. Put `# ` at the
# start of **every** line in at most 8 keys. Typing the comment three times would take far more.
# %% [starter]
def keys():
    return ""
# %% [hint]
# Visual **block** mode (`<C-v>`) selects a column. Select down two lines, then `I` inserts before the block on every line.
# %% [solution]
def keys():
    return "<C-v>jjI# <Esc>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("alpha\nbeta\ngamma\nomega\n")
t.keys(keys())
assert t.lines == ["# alpha", "# beta", "# gamma", "omega"], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 8, f"{nexus_lab.keycount(keys())} keys; use at most 8"
