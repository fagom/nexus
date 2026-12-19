# %% [lab] 40 | Marks that move
# %%
import nexus_lab

e = nexus_lab.nvim("alpha beta TODO one\nsecond line\nthird TODO two\n")
NS = "local ns = vim.api.nvim_create_namespace('demo')\n"
# A highlight is a mark with a range. Columns are zero-based and end_col is exclusive.
print(e.lua(NS + "local id = vim.api.nvim_buf_set_extmark(0, ns, 0, 11, { end_col = 15, hl_group = 'Search' }); return vim.api.nvim_buf_get_extmark_by_id(0, ns, id, { details = true })"))
# It follows the text: insert a line above and the mark is now on row 1.
e.lua("vim.api.nvim_buf_set_lines(0, 0, 0, false, { 'new first line' })")
print("after inserting a line above:", e.lua(NS + "return vim.api.nvim_buf_get_extmarks(0, ns, 0, -1, {})"))
# %%
# Virtual text is drawn after the line but is not part of it.
print(e.lua("""
local ns = vim.api.nvim_create_namespace('hints')
vim.api.nvim_buf_set_extmark(0, ns, 1, 0, { virt_text = { { ' <- 19 chars', 'WarningMsg' } }, virt_text_pos = 'eol' })
vim.api.nvim_buf_set_extmark(0, ns, 2, 0, { sign_text = '>>', virt_lines = { { { 'a virtual line', 'Comment' } } } })
local out = {}
for _, m in ipairs(vim.api.nvim_buf_get_extmarks(0, ns, 0, -1, { details = true })) do
  out[#out + 1] = { m[2], m[4].virt_text, m[4].sign_text, m[4].virt_lines }
end
return out
"""))
print("the buffer text is unchanged:", e.lines)
# %%
# Namespaces keep plugins apart: clearing one leaves the other.
print(e.lua("local hints = vim.api.nvim_create_namespace('hints'); vim.api.nvim_buf_clear_namespace(0, hints, 0, -1); return { #vim.api.nvim_buf_get_extmarks(0, hints, 0, -1, {}), #vim.api.nvim_buf_get_extmarks(0, vim.api.nvim_create_namespace('demo'), 0, -1, {}) }"))
# %%
# Your own highlight group, and a link to an existing one.
e.lua("vim.api.nvim_set_hl(0, 'MyAccent', { fg = '#ff8800', bold = true }); vim.api.nvim_set_hl(0, 'MyLink', { link = 'Comment' })")
print(e.lua("local a = vim.api.nvim_get_hl(0, { name = 'MyAccent' }); local l = vim.api.nvim_get_hl(0, { name = 'MyLink', link = true }); return { a.bold, a.fg, l.link }"))
# %% [task] Highlight every match
# Write `lua_code()` returning Lua that starts with `local needle = ...` and highlights every non-overlapping, plain-text occurrence of `needle` in the current buffer with an extmark (`hl_group = 'Search'`) in a namespace named `hl_demo`. Clear that namespace first, so that running it twice does not duplicate.
# **Return** the number of marks.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# For each line use `line:find(needle, start, true)` (the `true` means plain text) in a loop. It returns the one-based start and end, so the mark is at column `s - 1` with `end_col = e`. Continue from `e + 1`.
# %% [solution]
def lua_code():
    return """
local needle = ...
local ns = vim.api.nvim_create_namespace('hl_demo')
vim.api.nvim_buf_clear_namespace(0, ns, 0, -1)
local count = 0
for row, line in ipairs(vim.api.nvim_buf_get_lines(0, 0, -1, false)) do
  local start = 1
  while true do
    local s, e = line:find(needle, start, true)
    if not s then break end
    vim.api.nvim_buf_set_extmark(0, ns, row - 1, s - 1, { end_col = e, hl_group = 'Search' })
    count = count + 1
    start = e + 1
  end
end
return count
"""
# %% [check]
import nexus_lab
t = nexus_lab.nvim("one two one\nthree one\nnone\n")
assert t.lua(lua_code(), "one") == 4, "one in 'one two one', 'three one' and 'none'"
assert t.lua(lua_code(), "one") == 4, "running it twice must not duplicate the marks"
marks = t.lua("local ns = vim.api.nvim_create_namespace('hl_demo'); local r = {}; for _, m in ipairs(vim.api.nvim_buf_get_extmarks(0, ns, 0, -1, { details = true })) do r[#r + 1] = { m[2], m[3], m[4].end_col, m[4].hl_group } end; return r")
assert marks == [[0, 0, 3, "Search"], [0, 8, 11, "Search"], [1, 6, 9, "Search"], [2, 1, 4, "Search"]], f"Got {marks}"
assert t.lua(lua_code(), "zzz") == 0
assert t.lua("return #vim.api.nvim_buf_get_extmarks(0, vim.api.nvim_create_namespace('hl_demo'), 0, -1, {})") == 0
# %% [task] Long-line hints
# Write `lua_code()` returning Lua that starts with `local limit = ...` and, for each line **longer than** `limit` characters, adds virtual text at the end of the line, in a namespace named `longlines` that is cleared first. The text is a space, the line length and ` chars` (for example ` 23 chars`) with the highlight group `WarningMsg`
# and `virt_text_pos = 'eol'`. **Return** the number of marks.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# `vim.api.nvim_buf_set_extmark(0, ns, row, 0, { virt_text = { { text, 'WarningMsg' } }, virt_text_pos = 'eol' })` with a zero-based row. The length of a line is `#line`.
# %% [solution]
def lua_code():
    return """
local limit = ...
local ns = vim.api.nvim_create_namespace('longlines')
vim.api.nvim_buf_clear_namespace(0, ns, 0, -1)
local count = 0
for row, line in ipairs(vim.api.nvim_buf_get_lines(0, 0, -1, false)) do
  if #line > limit then
    vim.api.nvim_buf_set_extmark(0, ns, row - 1, 0, {
      virt_text = { { ' ' .. #line .. ' chars', 'WarningMsg' } },
      virt_text_pos = 'eol',
    })
    count = count + 1
  end
end
return count
"""
# %% [check]
import nexus_lab
t = nexus_lab.nvim("short\nthis line is rather long\nmid size\n")
assert t.lua(lua_code(), 8) == 1, "only the second line is longer than 8"
assert t.lua(lua_code(), 8) == 1, "running it again must not duplicate"
marks = t.lua("local ns = vim.api.nvim_create_namespace('longlines'); local r = {}; for _, m in ipairs(vim.api.nvim_buf_get_extmarks(0, ns, 0, -1, { details = true })) do r[#r + 1] = { m[2], m[4].virt_text, m[4].virt_text_pos } end; return r")
assert marks == [[1, [[" 24 chars", "WarningMsg"]], "eol"]], f"Got {marks}"
assert t.lua(lua_code(), 4) == 3, "with a limit of 4 all three lines are longer"
assert t.lua(lua_code(), 100) == 0
