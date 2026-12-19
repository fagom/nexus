# %% [task] Harder: watch a buffer, then let go
# Write `lua_code()` returning Lua that starts with `local limit = ...` and attaches to the current buffer so that each change to its lines adds one to the global `vim.g.changes` (start from 0). After `limit` changes the callback must **detach itself**, so later changes are not counted.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# `vim.api.nvim_buf_attach(0, false, { on_lines = function() ... end })`. Increase `vim.g.changes` inside, and `return true` once it has reached `limit`. Set `vim.g.changes = 0` before attaching.
# %% [solution]
def lua_code():
    return """
local limit = ...
vim.g.changes = 0
vim.api.nvim_buf_attach(0, false, {
  on_lines = function()
    vim.g.changes = vim.g.changes + 1
    if vim.g.changes >= limit then return true end
  end,
})
"""
# %% [check]
import nexus_lab
t = nexus_lab.nvim("a\nb\n")
t.lua(lua_code(), 3)
for _ in range(6):
    t.lua("vim.api.nvim_buf_set_lines(0, 0, 0, false, { 'x' })")
assert t.eval("g:changes") == 3, f"Expected 3 counted changes, got {t.eval('g:changes')}"
