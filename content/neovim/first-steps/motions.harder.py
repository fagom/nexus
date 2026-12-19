# %% [task] Harder: the end of a call
# Write `keys()` for the same code, cursor at line 1, column 1. Put the cursor on the **closing** bracket of the
# `sum(...)` call on line 2 in at most 5 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# Go down one line, find the opening bracket, then ask for its partner with `%`.
# %% [solution]
def keys():
    return "jf(%"
# %% [check]
import nexus_lab
CODE = "def total(items, tax):\n    subtotal = sum(i.price for i in items)\n    return subtotal * (1 + tax)\n"
t = nexus_lab.nvim(CODE)
t.keys(keys())
line = CODE.splitlines()[1]
want = (2, line.index(")") + 1)
assert t.cursor == want, f"Cursor is at {t.cursor}, expected {want}"
assert nexus_lab.keycount(keys()) <= 5, "Use at most 5 keys"
