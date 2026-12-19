# %% [lab] 30 | Line commands and :global
# %%
import nexus_lab

e = nexus_lab.nvim("pear\napple\n\nfig\n\nbanana\n")
e.cmd("2,3d")
print("after :2,3d  ->", e.lines)
e.set_text("one\ntwo\nthree\nfour\n")
e.cmd("1m$"); print(":1m$       ->", e.lines)
e.cmd("$t0"); print(":$t0       ->", e.lines)
# %%
e.set_text("pear\napple\nfig\nbanana\n")
e.cmd("sort"); print(":sort      ->", e.lines)
e.cmd("sort!"); print(":sort!     ->", e.lines)
e.cmd("%!sort -r"); print(":%!sort -r ->", e.lines)
# %%
# :global marks the matching lines first, then runs the command on each.
e.set_text("TODO one\nok\nTODO two\nok\n")
print(e.cmd("g/TODO/p"))
e.cmd("g/TODO/s/TODO/DONE/")
print(e.lines)
e.cmd("v/DONE/d")
print("after :v/DONE/d ->", e.lines)
# %%
# Moving every match to line 0 reverses their order.
e.set_text("x\nimport b\ny\nimport a\nz\n")
e.cmd("g/import/m0")
print(e.lines)
# %% [task] Remove blank lines
# Write `keys()` returning an Ex command (ending with `<CR>`) that deletes every line that is empty **or contains only
# spaces and tabs**.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `:g/pattern/d` deletes the lines matching a pattern. `^\s*$` matches a line with only white space.
# %% [solution]
def keys():
    return r":g/^\s*$/d<CR>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("a\n\nb\n   \n\t\nc\n\n")
t.keys(keys())
assert t.lines == ["a", "b", "c"], f"Got {t.lines}"
# %% [task] Reverse the lines
# Write `keys()` returning one Ex command (ending with `<CR>`) that reverses the order of all lines in the buffer.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `:g/^/m0` runs `:m0` on every line (every line matches `^`). Each line is put above the previous one.
# %% [solution]
def keys():
    return ":g/^/m0<CR>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("1\n2\n3\n4\n5\n")
t.keys(keys())
assert t.lines == ["5", "4", "3", "2", "1"], f"Got {t.lines}"
