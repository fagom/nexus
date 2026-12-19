# %% [lab] 25 | Watch the modes change
# %%
import nexus_lab

e = nexus_lab.nvim("The quick brown fox\njumps over the lazy dog\n")
print("mode:", e.mode, "cursor:", e.cursor)
# %%
# press() types keys and leaves the editor where they left it, so you can look at the mode.
e.press("i")
print("after i:", e.mode)
e.press("Hello, <Esc>")
print("after Esc:", e.mode, "|", e.lines[0])
# %%
# The same key means different things in different modes.
e.keys("0x")            # Normal mode: x deletes the character under the cursor
print(e.lines[0])
e.press("ix")           # Insert mode: x is just a letter
e.press("<Esc>")
print(e.lines[0])
# %%
# v starts Visual mode, a colon starts Command-line mode.
e.press("v")
print("after v:", e.mode)
e.press("<Esc>:")
print("after colon:", e.mode)
e.press("<Esc>d")
print("after d:", e.mode, "(operator-pending: waiting for a motion)")
e.press("<Esc>")
# %% [task] Append a closing bracket
# Write `keys()` that returns the key sequence to type. The buffer holds the single line `print('hi'` with the
# cursor at the start. Add the missing `)` at the **end** of the line.
# %% [starter]
def keys():
    return ""
# %% [hint]
# Capital `A` starts Insert mode at the end of the line. Finish with `<Esc>`.
# %% [solution]
def keys():
    return "A)<Esc>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("print('hi'\nprint('bye')\n")
t.keys(keys())
assert t.lines == ["print('hi')", "print('bye')"], f"Expected the bracket at the end of line 1, got {t.lines}"
assert t.mode == "n", f"You should finish in Normal mode, not {t.mode!r}"
# %% [task] Replace a word
# Write `keys()` for the buffer `hello world` with the cursor at the start. Change it to `hello vim`. Use
# one command that replaces a word and then types the new one.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `w` moves to the next word. `cw` deletes to the end of the word and starts Insert mode.
# %% [solution]
def keys():
    return "wcwvim<Esc>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("hello world\nsecond line\n")
t.keys(keys())
assert t.lines == ["hello vim", "second line"], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 8, f"{nexus_lab.keycount(keys())} keys is more than this edit needs"
