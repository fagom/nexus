# %% [lab] 30 | What each command stores
# %%
import nexus_lab

e = nexus_lab.nvim("alpha beta gamma\nsecond line\n")
e.keys("yiw")
print('after yiw   "" =', repr(e.reg('"')), ' 0 =', repr(e.reg("0")))
e.keys("wdiw")
print('after diw   "" =', repr(e.reg('"')), ' 0 =', repr(e.reg("0")), ' - =', repr(e.reg("-")))
# %%
# :registers lists them all (the exact text of the first lines).
print(e.cmd("registers")[:400])
# %%
# Characters and lines paste differently.
e.set_text("one two\nthree\n")
e.keys("yiwjp")
print("charwise p:", e.lines)
e.set_text("one two\nthree\n")
e.keys("yyjp")
print("linewise p:", e.lines)
# %%
# Named registers keep text safe; a capital letter appends.
e.set_text("red\ngreen\nblue\n")
e.keys('"ayyj"Ayyj"Ayy')
print(repr(e.reg("a")))
e.keys('G"ap')
print(e.lines)
# %% [task] Paste over a word, twice
# Write `keys()` for the lines `old`, `new`, `old` with the cursor on line 1. Replace **both** `old` words with
# `new`. Yank `new` once. Selecting a word and pasting over it puts the replaced word in the default register,
# so the second paste must read register `0`. Use at most 20 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `viwp` replaces the selected word with the default register, but now the default register holds the old text. `"0p` pastes the last yank.
# %% [solution]
def keys():
    return 'jyiwggviwpGviw"0p'
# %% [check]
import nexus_lab
t = nexus_lab.nvim("old\nnew\nold\n")
t.keys(keys())
assert t.lines == ["new", "new", "new"], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 20, "Use at most 20 keys"
# %% [task] Collect lines
# Write `keys()` for the lines `a`, `b`, `c` with the cursor on line 1. Without changing the text, collect line 1
# and line 3 into register `a` (in that order), so that register `a` holds `a` then `c`, each as a line.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `"ayy` yanks the line into `a`, and `"Ayy` appends the line to `a`.
# %% [solution]
def keys():
    return '"ayyG"Ayy'
# %% [check]
import nexus_lab
t = nexus_lab.nvim("a\nb\nc\n")
t.keys(keys())
assert t.lines == ["a", "b", "c"], f"The text must not change, got {t.lines}"
assert t.reg("a") == "a\nc\n", f"Register a holds {t.reg('a')!r}, expected 'a\\nc\\n'"
