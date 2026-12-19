# %% [lab] 25 | Insert mode without leaving it
# %%
import nexus_lab

e = nexus_lab.nvim("internationalization\ninterface\n\n")
e.keys("Gi" + "inter<C-n><Esc>")
print("Ctrl-n  :", e.lines[2])
e.set_text("internationalization\ninterface\n\n")
e.keys("Gi" + "inter<C-p><Esc>")
print("Ctrl-p  :", e.lines[2])
# %%
# Deleting while typing.
e.set_text("")
e.keys("ione two three<C-w><Esc>"); print("Ctrl-w:", e.lines)
e.set_text("")
e.keys("ione two three<C-u>x<Esc>"); print("Ctrl-u:", e.lines)
# %%
# Ctrl-o runs one Normal-mode command.
e.set_text("")
e.keys("ihello world<C-o>0>> <Esc>"); print(e.lines)
# %%
# Digraphs and abbreviations.
e.set_text("")
e.keys("ie<C-k>e:<Esc>"); print(e.lines)
e.set_text("")
e.cmd("iabbrev teh the")
e.keys("iteh quick teh <Esc>"); print(e.lines)
# %% [task] Complete a word
# Write `keys()` for the buffer `internationalization`, `interface`, and an empty third line. The cursor is on line 1. Go to the third
# line and type `interface` by typing only `inter` and completing it. Use at most 12 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `G` goes to the empty line, `i` starts Insert mode. `Ctrl-p` completes with the previous match, which is `interface` (the nearest one above), and `Ctrl-n` with the next one, which here wraps to the first line.
# %% [solution]
def keys():
    return "Giinter<C-p><Esc>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("internationalization\ninterface\n\n")
t.keys(keys())
assert t.lines == ["internationalization", "interface", "interface"], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 12
# %% [task] Replace the last word
# Write `keys()` for the line `hello wrold`. Without moving the cursor to the middle of the word, fix the typo by going to the end
# of the line, deleting the last word **in Insert mode** and typing it again, so that the line is `hello world`.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `A` appends at the end. `Ctrl-w` deletes the word before the cursor.
# %% [solution]
def keys():
    return "A<C-w>world<Esc>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("hello wrold\nsecond\n")
t.keys(keys())
assert t.lines == ["hello world", "second"], f"Got {t.lines}"
assert "<C-w>" in keys(), "Use Ctrl-w inside Insert mode"
