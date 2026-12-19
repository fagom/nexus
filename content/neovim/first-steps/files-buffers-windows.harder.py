# %% [task] Harder: keep one file
# Write `keep_only(e, name)`. The editor `e` has several files open, in several windows, some with unsaved
# changes you do not need. Leave **one** window showing `name`, and no other listed buffer.
# %% [starter]
def keep_only(e, name):
    pass
# %% [hint]
# `:only` closes the other windows. Deleting the other buffers needs `!` (or `force = true` in the API) when they are modified.
# %% [solution]
def keep_only(e, name):
    e.cmd(f"edit {name}")
    e.cmd("only")
    e.lua("""
        local cur = vim.api.nvim_get_current_buf()
        for _, b in ipairs(vim.api.nvim_list_bufs()) do
          if b ~= cur and vim.bo[b].buflisted then vim.api.nvim_buf_delete(b, {force = true}) end
        end""")
# %% [check]
import nexus_lab
t = nexus_lab.nvim("", files={"a.txt": "a", "b.txt": "b", "c.txt": "c"})
t.cmd("edit a.txt"); t.cmd("vsplit b.txt"); t.cmd("split c.txt")
t.keys("ofoo<Esc>")
keep_only(t, "b.txt")
wins = t.lua("return #vim.api.nvim_tabpage_list_wins(0)")
names = t.lua("""local o = {} for _, b in ipairs(vim.fn.getbufinfo({buflisted = 1})) do o[#o+1] = vim.fn.fnamemodify(b.name, ':t') end return o""")
assert wins == 1, f"{wins} windows are open; there should be 1"
assert names == ["b.txt"], f"Listed buffers: {names}"
