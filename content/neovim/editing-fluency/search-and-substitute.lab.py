# %% [lab] 30 | Search and replace in a real buffer
# %%
import nexus_lab

TEXT = "count counter recount count\nthe count is 3\nCount again\n"
e = nexus_lab.nvim(TEXT)
e.keys("/count<CR>")
print("first /count ->", e.cursor)
e.keys("n"); print("n ->", e.cursor)
e.keys("N"); print("N ->", e.cursor)
# %%
# * searches for the word under the cursor, as a whole word.
e.keys("gg0*"); print("* ->", e.cursor)
# %%
# Case: ignorecase and smartcase together are the usual setting.
e.cmd("set ignorecase smartcase")
e.keys("gg0/count<CR>"); print("lower-case pattern, any case:", e.cursor)
e.keys("gg0/Count<CR>"); print("capital in the pattern, exact:", e.cursor)
e.cmd("set noignorecase nosmartcase")
# %%
# :s with a range and flags. Without g only the first match per line changes.
e.set_text(TEXT)
e.cmd("%s/count/N/")
print(e.lines)
e.set_text(TEXT)
e.cmd("%s/count/N/g")
print(e.lines)
e.set_text(TEXT)
print(e.cmd("%s/count/N/gn"), "<- the n flag only counts")
# %% [task] Rename a variable
# Write `keys()` that renames the variable `count` to `total` on **every line**, but not `counter` or `recount`. The
# text is `count counter recount count` on the first line and `the count is 3` on the second. Return an Ex
# command, ending with `<CR>`.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `\<` and `\>` match the start and end of a word. Do not forget `%` for all lines and `g` for every match per line.
# %% [solution]
def keys():
    return r":%s/\<count\>/total/g<CR>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("count counter recount count\nthe count is 3\ncounting\n")
t.keys(keys())
assert t.lines == ["total counter recount total", "the total is 3", "counting"], f"Got {t.lines}"
# %% [task] Swap with groups
# Write `keys()` that changes every line of the form `Rao, Asha` into `Asha Rao`. Return an Ex command, ending with
# `<CR>`. Use `\v` so that the groups can be written with plain parentheses.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `\v(\w+), (\w+)` captures two words, and `\2 \1` writes them back in the opposite order.
# %% [solution]
def keys():
    return r":%s/\v(\w+), (\w+)/\2 \1/<CR>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("Rao, Asha\nIyer, Dev\nno comma here\n")
t.keys(keys())
assert t.lines == ["Asha Rao", "Dev Iyer", "no comma here"], f"Got {t.lines}"
