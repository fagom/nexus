# %% [task] Harder: imports to the top, in order
# Write `keys()` returning one Ex command (ending with `<CR>`) that moves every line starting with `import` to the top of
# the buffer **keeping their original order**, and leaves the other lines in their order below. `:g/import/m0` would reverse them.
# %% [starter]
def keys():
    return ""
# %% [hint]
# Instead of moving the imports up, move everything that is **not** an import to the end: `:v` runs a command on lines that do not match.
# %% [solution]
def keys():
    return r":v/^import/m$<CR>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("x = 1\nimport b\ny = 2\nimport a\nz = 3\nimport c\n")
t.keys(keys())
assert t.lines == ["import b", "import a", "import c", "x = 1", "y = 2", "z = 3"], f"Got {t.lines}"
