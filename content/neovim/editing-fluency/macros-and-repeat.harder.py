# %% [task] Harder: a macro that repeats itself
# Write `keys()` for the lines `a`, `b`, `c`, `d`, `e` with the cursor on line 1. Prefix **every** line with `- `
# using one recording and one playback, with no count. The macro must call itself, so it runs until `j` fails on the last
# line. At most 18 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# Clear the register first with `qaq`, then record `0i- <Esc>j@a` into it, and play it once. The `@a` inside the macro calls it again.
# %% [solution]
def keys():
    return "qaqqa0i- <Esc>j@aq@a"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("a\nb\nc\nd\ne\n")
t.keys(keys())
assert t.lines == ["- a", "- b", "- c", "- d", "- e"], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 18, "Use at most 18 keys"
