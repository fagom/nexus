# %% [task] Harder: edit inside a tag
# Write `keys()`. The buffer is a small HTML list and the cursor is at line 1, column 1. Change the text of the
# **second** item from `two` to `three`, without touching anything else, in at most 12 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# Go down to the second item, then change the text **inside the tag** with the `it` text object.
# %% [solution]
def keys():
    return "jjcitthree<Esc>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("<ul>\n  <li>one</li>\n  <li>two</li>\n</ul>\n")
t.keys(keys())
assert t.lines == ["<ul>", "  <li>one</li>", "  <li>three</li>", "</ul>"], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 12, "Use at most 12 keys"
