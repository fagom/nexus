# %% [task] Harder: a jump list in a float
# Write `lua_code()` returning Lua that collects the lines of the current buffer containing the plain text `TODO` and shows them in a floating window as `<line number>: <text>`, one per row. The float must be entered (`enter = true`) and have a **buffer-local** Normal-mode `<CR>` mapping that
# closes the float and moves the cursor of the original window to that line (column 0) and makes that window current. **Return** the float's window id.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# Remember `origin = vim.api.nvim_get_current_win()` first. Build the items, create a scratch buffer, open the float with `nvim_open_win(buf, true, ...)`. In the mapping read `tonumber(vim.api.nvim_get_current_line():match('^(%d+):'))`, close the float with `nvim_win_close(win, true)`, then `nvim_win_set_cursor(origin, { n, 0 })` and `nvim_set_current_win(origin)`.
# %% [solution]
def lua_code():
    return """
local origin = vim.api.nvim_get_current_win()
local items = {}
for i, line in ipairs(vim.api.nvim_buf_get_lines(0, 0, -1, false)) do
  if line:find('TODO', 1, true) then items[#items + 1] = i .. ': ' .. line end
end
local buf = vim.api.nvim_create_buf(false, true)
vim.api.nvim_buf_set_lines(buf, 0, -1, false, items)
vim.bo[buf].bufhidden = 'wipe'
local win = vim.api.nvim_open_win(buf, true, {
  relative = 'editor', width = 40, height = math.max(#items, 1), row = 2, col = 10, style = 'minimal', border = 'rounded',
})
vim.keymap.set('n', '<CR>', function()
  local n = tonumber(vim.api.nvim_get_current_line():match('^(%d+):'))
  vim.api.nvim_win_close(win, true)
  if n then
    vim.api.nvim_win_set_cursor(origin, { n, 0 })
    vim.api.nvim_set_current_win(origin)
  end
end, { buffer = buf })
return win
"""
# %% [check]
import nexus_lab
t = nexus_lab.nvim("a\nTODO first\nb\nc\nTODO second\nd\n")
origin = t.lua("return vim.api.nvim_get_current_win()")
win = t.lua(lua_code())
assert t.lua("return vim.api.nvim_get_current_win()") == win, "the float should be entered"
assert t.lua("return vim.api.nvim_buf_get_lines(vim.api.nvim_win_get_buf(...), 0, -1, false)", win) == ["2: TODO first", "5: TODO second"]
t.cmd("call cursor(2, 1)")
t.keys("<CR>")
assert not t.lua("return vim.api.nvim_win_is_valid(...)", win), "<CR> should close the float"
assert t.lua("return vim.api.nvim_get_current_win()") == origin, "the original window should be current again"
assert t.cursor[0] == 5, f"the cursor should be on line 5, it is on {t.cursor}"
