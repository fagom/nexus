# %% [lab] 40 | Build with the API
# %%
import nexus_lab

e = nexus_lab.nvim("alpha\nbeta\ngamma\n")
print("buffers:", e.lua("return vim.api.nvim_list_bufs()"), "windows:", e.lua("return vim.api.nvim_list_wins()"), "editor size:", e.lua("return { vim.o.columns, vim.o.lines }"))
# Reading and writing lines: zero-based, end exclusive, -1 means the end.
print(e.lua("return vim.api.nvim_buf_get_lines(0, 0, 2, false)"), e.lua("return vim.api.nvim_buf_get_lines(0, -2, -1, false)"))
e.lua("vim.api.nvim_buf_set_lines(0, 1, 2, false, { 'BETA', 'beta two' })")
print(e.lines)
# %%
# Text inside a line: a range of columns, again zero-based with an exclusive end.
e.lua("vim.api.nvim_buf_set_text(0, 0, 1, 0, 3, { 'LPH' })")
print(e.lines[0])
# Insert at both ends of a word: do the later column first, so that the earlier one is still right.
e.set_text("say hello there\n")
e.lua("vim.api.nvim_buf_set_text(0, 0, 9, 0, 9, { '>' }); vim.api.nvim_buf_set_text(0, 0, 4, 0, 4, { '<' })")
print(e.lines)
# %%
# A scratch buffer in a floating window.
e.set_text("one\n")
print(e.lua("""
local buf = vim.api.nvim_create_buf(false, true)       -- not listed, scratch
vim.api.nvim_buf_set_lines(buf, 0, -1, false, { 'a floating', 'message' })
vim.bo[buf].modifiable = false
local win = vim.api.nvim_open_win(buf, false, { relative = 'editor', width = 20, height = 2, row = 3, col = 10, style = 'minimal', border = 'single' })
local c = vim.api.nvim_win_get_config(win)
return { c.relative, c.row, c.col, c.width, c.height, vim.bo[buf].buftype, vim.bo[buf].buflisted, #vim.api.nvim_list_wins() }
"""))
# %%
# Watching a buffer: on_lines runs after each change. Returning true detaches it.
e.lua("""
vim.g.seen = 0
vim.api.nvim_buf_attach(0, false, { on_lines = function() vim.g.seen = vim.g.seen + 1; if vim.g.seen >= 2 then return true end end })
""")
for _ in range(4):
    e.lua("vim.api.nvim_buf_set_lines(0, 0, 0, false, { 'x' })")
print("changes seen after four edits:", e.eval("g:seen"))
# %% [task] A centered floating window
# Write `lua_code()` returning Lua that starts with `local lines = ...` and shows `lines` in a **scratch buffer** inside a **floating window** centred in the editor, 30 columns wide and as tall as the number of lines.
# The buffer must be scratch (`buftype=nofile`), unlisted, wiped when hidden (`bufhidden=wipe`) and not modifiable. **Return** `{ buf = buf, win = win }`. Centre with `row = floor((vim.o.lines - height) / 2)` and `col = floor((vim.o.columns - width) / 2)`.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# `nvim_create_buf(false, true)`, then `nvim_buf_set_lines(buf, 0, -1, false, lines)`, then set `vim.bo[buf].modifiable = false` and `vim.bo[buf].bufhidden = 'wipe'`, then `nvim_open_win(buf, false, { relative = 'editor', width = 30, height = #lines, row = ..., col = ..., style = 'minimal' })`.
# %% [solution]
def lua_code():
    return """
local lines = ...
local buf = vim.api.nvim_create_buf(false, true)
vim.api.nvim_buf_set_lines(buf, 0, -1, false, lines)
vim.bo[buf].modifiable = false
vim.bo[buf].bufhidden = 'wipe'
local width, height = 30, #lines
local win = vim.api.nvim_open_win(buf, false, {
  relative = 'editor', width = width, height = height, style = 'minimal', border = 'rounded',
  row = math.floor((vim.o.lines - height) / 2), col = math.floor((vim.o.columns - width) / 2),
})
return { buf = buf, win = win }
"""
# %% [check]
import nexus_lab
t = nexus_lab.nvim("text\n")
lines = ["one", "two", "three"]
r = t.lua(lua_code(), lines)
buf, win = r["buf"], r["win"]
assert t.lua("return vim.api.nvim_buf_get_lines(..., 0, -1, false)", buf) == lines
assert t.lua("return vim.bo[...].buftype", buf) == "nofile", "make it a scratch buffer"
assert t.lua("return vim.bo[...].bufhidden", buf) == "wipe"
assert t.lua("return vim.bo[...].buflisted", buf) is False
assert t.lua("return vim.bo[...].modifiable", buf) is False
c = t.lua("return vim.api.nvim_win_get_config(...)", win)
assert c["relative"] == "editor", "the window must float"
assert (c["width"], c["height"]) == (30, 3), f"size is {(c['width'], c['height'])}"
assert (c["row"], c["col"]) == ((24 - 3) // 2, (80 - 30) // 2), f"position is {(c['row'], c['col'])}"
# %% [task] Quote the word under the cursor
# Write `lua_code()` returning Lua that puts a double quote before and after the word under the cursor (letters, digits and underscore), **without** `:normal`: use `nvim_buf_set_text`. If the cursor is not on a word character, change nothing.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# `vim.api.nvim_win_get_cursor(0)` gives `{ row, col }` with a one-based row and a zero-based column. Find the start and end of the word in the line with two loops. Insert the closing quote first, then the opening one, so the opening column is still correct.
# %% [solution]
def lua_code():
    return """
local row, col = unpack(vim.api.nvim_win_get_cursor(0))
local line = vim.api.nvim_get_current_line()
local function word(i) return line:sub(i, i):match('[%w_]') ~= nil end
if not word(col + 1) then return end
local s, e = col + 1, col + 1
while s > 1 and word(s - 1) do s = s - 1 end
while e < #line and word(e + 1) do e = e + 1 end
vim.api.nvim_buf_set_text(0, row - 1, e, row - 1, e, { '"' })
vim.api.nvim_buf_set_text(0, row - 1, s - 1, row - 1, s - 1, { '"' })
"""
# %% [check]
import nexus_lab
for text, col, want in (("say hello there", 6, 'say "hello" there'), ("hello", 1, '"hello"'), ("a foo_bar", 9, 'a "foo_bar"'), ("a b", 2, "a b")):
    t = nexus_lab.nvim(text + "\n")
    t.cmd(f"call cursor(1, {col})")
    t.lua(lua_code())
    assert t.lines == [want], f"cursor at column {col} in {text!r}: got {t.lines}"
