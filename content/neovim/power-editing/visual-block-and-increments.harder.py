# %% [task] Harder: number a column
# Write `keys()` for four lines containing `0` each (cursor on line 1). Turn them into `1`, `2`, `3`, `4` using Visual mode and the command
# that adds an **increasing** amount to each line. At most 5 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# Select the lines with `VG`, then press `g` and `Ctrl-a`. A plain `Ctrl-a` would add one to every line.
# %% [solution]
def keys():
    return "VGg<C-a>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("0\n0\n0\n0\n")
t.keys(keys())
assert t.lines == ["1", "2", "3", "4"], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 5
