# %% [task] Harder: one Insert session
# Write `keys()` for an empty buffer. Type `hello world` and then, **without leaving Insert mode**, jump to the start of the line and type
# `# ` there, so that the line is `# hello world`. The only `<Esc>` allowed is the last key.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `Ctrl-o` runs one Normal-mode command from Insert mode. Use it with `0` or `^`.
# %% [solution]
def keys():
    return "ihello world<C-o>0# <Esc>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("")
t.keys(keys())
assert t.lines == ["# hello world"], f"Got {t.lines}"
assert keys().count("<Esc>") == 1 and keys().endswith("<Esc>"), "Leave Insert mode only once, at the end"
