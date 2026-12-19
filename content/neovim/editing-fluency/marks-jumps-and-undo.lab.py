# %% [lab] 30 | Marks, jumps and undo states
# %%
import nexus_lab

e = nexus_lab.nvim("".join(f"line {i}\n" for i in range(1, 9)))
e.keys("3Gwma")      # w moves onto the 3, so the mark is not in column 1
e.keys("6G")
print("mark a:", e.mark("a"), " cursor:", e.cursor)
e.keys("'a"); print("'a ->", e.cursor)
e.keys("6G`a"); print("`a ->", e.cursor)
# %%
# The jump list records big moves. Ctrl-o goes back, Ctrl-i forward.
e.keys("gg"); e.keys("G"); e.keys("4G")
print("at", e.cursor)
e.keys("<C-o>"); print("Ctrl-o ->", e.cursor)
e.keys("<C-o>"); print("Ctrl-o ->", e.cursor)
e.keys("<C-i>"); print("Ctrl-i ->", e.cursor)
# %%
# The change list remembers where you edited.
e.set_text("alpha\nbeta\ngamma\ndelta\n")
e.keys("A!<Esc>")          # change on line 1
e.keys("3GA?<Esc>")        # change on line 3
e.keys("G")
e.keys("g;"); print("g; ->", e.cursor)
e.keys("g;"); print("g; ->", e.cursor)
# %%
# The undo tree: u/Ctrl-r follow one branch, g-/g+ follow time.
e.set_text("x\n")
e.keys("Aa<Esc>")
e.keys("u")
e.keys("Ab<Esc>")
tree = e.eval("undotree()")
print("text now:", e.lines, " seq_cur:", tree["seq_cur"], " seq_last:", tree["seq_last"])
e.keys("g-"); print("g- ->", e.lines)
# %% [task] Delete between a mark and here
# Write `keys()` for six lines, `1` to `6`, with the cursor on **line 2**. Delete lines 2, 3 and 4 by setting a mark
# on line 2, moving down two lines, and deleting up to the mark. At most 8 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `ma` sets mark a. `d'a` deletes from the cursor line to the marked line, whole lines.
# %% [solution]
def keys():
    return "ma2jd'a"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("1\n2\n3\n4\n5\n6\n")
t.keys("j")
t.keys(keys())
assert t.lines == ["1", "5", "6"], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 8
# %% [task] Bring back an undone edit
# Write `keys()` for a buffer holding `x`. Append `a`, undo it, then append `b` (so the `a` edit is now on another
# branch of the undo tree). Finally return to the text `xa` using the undo tree, without typing `a` a second time.
# %% [starter]
def keys():
    return ""
# %% [hint]
# After the second edit, `g-` goes to the previous text state in time order, which is the one with `a`.
# %% [solution]
def keys():
    return "Aa<Esc>uAb<Esc>g-"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("x\n")
t.keys(keys())
assert t.lines == ["xa"], f"Got {t.lines}"
assert keys().count("Aa") == 1, "Type the `a` edit only once"
