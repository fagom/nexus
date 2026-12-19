# %% [lab] 30 | Buffers, windows and tabs
# %%
import nexus_lab

e = nexus_lab.nvim("", files={"a.txt": "alpha\n", "b.txt": "bravo\n", "c.txt": "charlie\n"})
e.cmd("edit a.txt")
e.cmd("edit b.txt")
print(e.cmd("ls"))
# %%
def layout(e):
    return e.lua("""
        local out = {}
        for _, w in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
          out[#out + 1] = vim.fn.fnamemodify(vim.api.nvim_buf_get_name(vim.api.nvim_win_get_buf(w)), ":t")
        end
        return out""")

print("windows:", layout(e))
e.cmd("vsplit c.txt")
print("windows:", layout(e))
e.keys("<C-w>l")
print("now in:", e.lua("return vim.fn.expand('%:t')"))
# %%
# Closing a window leaves its buffer loaded.
e.cmd("close")
print("windows:", layout(e))
print(e.cmd("ls"))
# %% [task] Two files side by side
# Write `side_by_side(e, left, right)`. The editor `e` starts with a single window. Make **two** windows
# next to each other (a vertical split): `left` in the left window and `right` in the right window.
# %% [starter]
def side_by_side(e, left, right):
    pass
# %% [hint]
# `:edit` loads a file into the current window; `:vsplit file` opens one in a new window to its **left**.
# %% [solution]
def side_by_side(e, left, right):
    e.cmd(f"edit {right}")
    e.cmd(f"leftabove vsplit {left}")
# %% [check]
import nexus_lab
t = nexus_lab.nvim("", files={"one.txt": "1\n", "two.txt": "2\n"})
side_by_side(t, "one.txt", "two.txt")
got = t.lua("""
    local res = {}
    for _, w in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
      res[#res + 1] = {vim.fn.fnamemodify(vim.api.nvim_buf_get_name(vim.api.nvim_win_get_buf(w)), ":t"), vim.api.nvim_win_get_position(w)[2]}
    end
    table.sort(res, function(a, b) return a[2] < b[2] end)
    return res""")
assert [g[0] for g in got] == ["one.txt", "two.txt"], f"Left to right should be one.txt, two.txt; got {got}"
assert got[0][1] < got[1][1], "The windows must be side by side, not stacked"
# %% [task] List the open files
# Write `open_files(e)`. Return the **sorted base names** of the files loaded in listed buffers, such as
# `["a.txt", "b.txt"]`. Ignore buffers with no name.
# %% [starter]
def open_files(e):
    return []
# %% [hint]
# `vim.fn.getbufinfo({"buflisted": 1})` returns the listed buffers, each with a `name`.
# %% [solution]
def open_files(e):
    names = e.lua("""
        local out = {}
        for _, b in ipairs(vim.fn.getbufinfo({buflisted = 1})) do
          if b.name ~= "" then out[#out + 1] = vim.fn.fnamemodify(b.name, ":t") end
        end
        return out""")
    return sorted(names)
# %% [check]
import nexus_lab
t = nexus_lab.nvim("", files={"a.txt": "a", "b.txt": "b", "c.txt": "c"})
assert open_files(t) == [], f"A new editor has no named buffers, got {open_files(t)}"
t.cmd("edit c.txt"); t.cmd("edit a.txt"); t.cmd("vsplit b.txt")
assert open_files(t) == ["a.txt", "b.txt", "c.txt"], open_files(t)
t.cmd("bdelete c.txt")
assert open_files(t) == ["a.txt", "b.txt"], open_files(t)
