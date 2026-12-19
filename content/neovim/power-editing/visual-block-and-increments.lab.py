# %% [lab] 30 | Blocks and numbers
# %%
import nexus_lab

e = nexus_lab.nvim("alpha\nbeta\ngamma\n")
e.press("<C-v>jj")
print("mode:", e.mode, "(ctrl-v is shown as \\x16)")
e.press("<Esc>")
e.keys("<C-v>jjIX<Esc>")
print(e.lines)
# %%
# A rectangle edit with ragged lines: $ extends to the end of each line.
e.set_text("short\nlonger line\nmid\n")
e.keys("<C-v>jjA!<Esc>"); print("A only:", e.lines)
e.set_text("short\nlonger line\nmid\n")
e.keys("<C-v>jj$A!<Esc>"); print("$A    :", e.lines)
# %%
# gv reselects, o flips the cursor to the other end, c replaces the block.
e.set_text("abcdef\nabcdef\nabcdef\n")
e.keys("l<C-v>jjlc__<Esc>")
print(e.lines)
# %%
# Numbers.
e.set_text("item 9\nitem 9\nitem 9\n")
e.keys("<C-a>"); print(e.lines[0])
e.keys("5<C-x>"); print(e.lines[0])
e.keys("jVG<C-a>"); print("V G Ctrl-a:", e.lines)
e.set_text("0\n0\n0\n0\n")
e.keys("VGg<C-a>"); print("g Ctrl-a :", e.lines)
# %% [task] Append to ragged lines
# Write `keys()` for the lines `short`, `longer line`, `mid` (cursor on line 1). Add a semicolon at the **end of each** line,
# using Visual block mode. At most 8 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# After `Ctrl-v` and `jj`, press `$` so that the block reaches the end of every line, then `A`.
# %% [solution]
def keys():
    return "<C-v>jj$A;<Esc>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("short\nlonger line\nmid\nother\n")
t.keys(keys())
assert t.lines == ["short;", "longer line;", "mid;", "other"], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 8
# %% [task] Delete a column
# Write `keys()` for the lines `name: Asha`, `name: Dev`, `name: Meera` (cursor on line 1, column 1). Remove the `name: `
# prefix (six characters) from all three lines using a block. At most 8 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# Select three lines in block mode, extend the block five characters to the right, then delete it.
# %% [solution]
def keys():
    return "<C-v>jj5ld"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("name: Asha\nname: Dev\nname: Meera\nname: keep\n")
t.keys(keys())
assert t.lines == ["Asha", "Dev", "Meera", "name: keep"], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 8
