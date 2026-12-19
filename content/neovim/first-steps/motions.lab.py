# %% [lab] 30 | Move around a function
# %%
import nexus_lab

CODE = """def total(items, tax):
    subtotal = sum(i.price for i in items)
    return subtotal * (1 + tax)
"""
e = nexus_lab.nvim(CODE)
print("start:", e.cursor)
# %%
# Positions are (line, column), counted from 1, as the ruler shows them.
for k in ["w", "w", "$", "j", "0", "^", "G"]:
    e.keys(k)
    print(f"{k!r:5} -> {e.cursor}")
# %%
# w stops at punctuation too; W does not.
e.keys("gg0")
e.keys("ww"); print("ww:", e.cursor)
e.keys("gg0"); e.keys("WW"); print("WW:", e.cursor)
# %%
# f and t find a character on the line; ; repeats the find.
e.keys("gg0f,"); print("f, ->", e.cursor)
e.keys("2j0"); e.keys("f("); print("f( ->", e.cursor)
e.keys("%"); print("%  ->", e.cursor)
# %% [task] Land on a word
# Write `keys()` for the code above with the cursor at line 1, column 1. Move the cursor onto the **s** of
# `subtotal` on the **last** line (the one that starts with `return`). Use at most 4 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `G` goes to the last line but keeps the column, which is a space. A word motion then lands on `return`.
# %% [solution]
def keys():
    return "Gww"
# %% [check]
import nexus_lab
CODE = "def total(items, tax):\n    subtotal = sum(i.price for i in items)\n    return subtotal * (1 + tax)\n"
t = nexus_lab.nvim(CODE)
t.keys(keys())
want = (3, CODE.splitlines()[2].index("subtotal") + 1)
assert t.cursor == want, f"Cursor is at {t.cursor}, expected {want}"
assert nexus_lab.keycount(keys()) <= 4, f"{nexus_lab.keycount(keys())} keys; use at most 4"
# %% [task] Find a bracket
# Write `keys()`. From line 1, column 1, put the cursor on the **opening** bracket of `(1 + tax)` on the last line
# in at most 3 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `G` jumps to the last line, and `f(` finds the next bracket on that line.
# %% [solution]
def keys():
    return "Gf("
# %% [check]
import nexus_lab
CODE = "def total(items, tax):\n    subtotal = sum(i.price for i in items)\n    return subtotal * (1 + tax)\n"
t = nexus_lab.nvim(CODE)
t.keys(keys())
want = (3, CODE.splitlines()[2].index("(") + 1)
assert t.cursor == want, f"Cursor is at {t.cursor}, expected {want}"
assert nexus_lab.keycount(keys()) <= 3, "Use at most 3 keys"
