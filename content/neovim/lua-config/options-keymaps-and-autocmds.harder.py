# %% [task] Harder: a counted mapping
# Write `init_lua()` that sets the leader to a space and maps `<leader>d` in Normal mode to a **Lua function** that duplicates the current line below
# itself as many times as the count the user typed (once if no count), leaving the cursor where it was. `3<leader>d` makes three copies.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# Inside the callback `vim.v.count1` is the count, or 1. Build a list with that many copies and insert it with `vim.api.nvim_buf_set_lines(0, row, row, false, copies)`, where `row` is the cursor line.
# %% [solution]
def init_lua():
    return """
vim.g.mapleader = ' '
vim.keymap.set('n', '<leader>d', function()
  local line = vim.api.nvim_get_current_line()
  local row = vim.api.nvim_win_get_cursor(0)[1]
  local copies = {}
  for _ = 1, vim.v.count1 do copies[#copies + 1] = line end
  vim.api.nvim_buf_set_lines(0, row, row, false, copies)
end, { desc = 'Duplicate line' })
"""
# %% [check]
import nexus_lab
t = nexus_lab.Nvim("a\nb\n", config={"init.lua": init_lua()})
t.keys("3 d")
assert t.lines == ["a", "a", "a", "a", "b"], f"Got {t.lines}"
assert t.cursor[0] == 1
t.keys(" d")
assert t.lines == ["a", "a", "a", "a", "a", "b"], f"Got {t.lines}"
