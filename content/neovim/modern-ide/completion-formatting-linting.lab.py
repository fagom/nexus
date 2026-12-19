# %% [lab] 35 | Complete, format, lint
# %%
import nexus_lab

e = nexus_lab.nvim("alpha beta\n")
# A completefunc is called twice: first to find where the word starts, then with the prefix to get candidates.
e.lua("""
function _G.words(findstart, base)
  if findstart == 1 then
    local before = vim.api.nvim_get_current_line():sub(1, vim.fn.col('.') - 1)
    return #before - #before:match('%w*$')
  end
  local out = {}
  for _, w in ipairs({ 'foo', 'foobar', 'baz' }) do
    if vim.startswith(w, base) then out[#out + 1] = w end
  end
  return out
end
vim.bo.completefunc = 'v:lua.words'
""")
e.set_text("\n"); e.keys("ifoob<C-x><C-u><Esc>"); print("completed:", e.lines)
# %%
# A snippet: placeholders and tab stops, in the LSP snippet syntax.
e.set_text("")
e.lua("vim.snippet.expand('for ${1:item} in ${2:items}:')")
e.press("<Esc>"); print(e.lines)
# %%
# Formatting is text in, text out. The formatter here is sed.
e.set_text("a   \nb\t\nc\n")
res = e.lua("""
local text = table.concat(vim.api.nvim_buf_get_lines(0, 0, -1, false), '\\n') .. '\\n'
local r = vim.system({ 'sed', 's/[[:space:]]*$//' }, { stdin = text, text = true }):wait()
return { r.code, r.stdout }
""")
print(res)
# %%
# Linting: parse "file:line:col: message" into diagnostics.
e.set_text("one\ntwo\nthree\n")
OUTPUT = "x.txt:2:1: style problem\nx.txt:3:3: worse\n"
e.lua("""
local ns = vim.api.nvim_create_namespace('demo-lint')
local list = {}
for line, col, msg in (...):gmatch('[^:\\n]+:(%d+):(%d+): ([^\\n]*)') do
  list[#list + 1] = { lnum = tonumber(line) - 1, col = tonumber(col) - 1, message = msg, severity = vim.diagnostic.severity.WARN }
end
vim.diagnostic.set(ns, 0, list)
""", OUTPUT)
print(e.lua("return vim.tbl_map(function(d) return { d.lnum, d.col, d.message } end, vim.diagnostic.get(0))"))
# %%
# The same text as quickfix entries: errorformat describes the line shape, and setqflist parses the lines with it.
e.lua("vim.fn.setqflist({}, ' ', { lines = vim.split(..., '\\n', { trimempty = true }), efm = '%f:%l:%c: %m' })", OUTPUT)
print(e.lua("return vim.tbl_map(function(q) return { q.lnum, q.col, q.text } end, vim.fn.getqflist())"))
# %% [task] Format with a program
# Write `init_lua()` that defines a global function `format_buffer(cmd)`. It pipes the current buffer through the command (a list such as `{ 'sed', 's/[[:space:]]*$//' }`) with `vim.system`.
# If the command exits with 0 and its output differs from the buffer, it replaces the lines, keeps the cursor where it was and returns `true`. Otherwise it leaves the buffer alone and returns `false`.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# `vim.system(cmd, { stdin = text, text = true }):wait()` gives `.code` and `.stdout`. Split the output with `vim.split(out, '\n', { plain = true })` and drop a final empty item. Save the view with `vim.fn.winsaveview()` before `nvim_buf_set_lines` and restore it after.
# %% [solution]
def init_lua():
    return """
function _G.format_buffer(cmd)
  local lines = vim.api.nvim_buf_get_lines(0, 0, -1, false)
  local res = vim.system(cmd, { stdin = table.concat(lines, '\\n') .. '\\n', text = true }):wait()
  if res.code ~= 0 then return false end
  local out = vim.split(res.stdout, '\\n', { plain = true })
  if out[#out] == '' then table.remove(out) end
  if vim.deep_equal(out, lines) then return false end
  local view = vim.fn.winsaveview()
  vim.api.nvim_buf_set_lines(0, 0, -1, false, out)
  vim.fn.winrestview(view)
  return true
end
"""
# %% [check]
import nexus_lab
t = nexus_lab.Nvim("a  \nb\t\nc\n", config={"init.lua": init_lua()})
t.cmd("call cursor(2, 1)")
assert t.lua("return format_buffer(...)", ["sed", "s/[[:space:]]*$//"]) is True
assert t.lines == ["a", "b", "c"], f"Got {t.lines}"
assert t.cursor[0] == 2, "the cursor should stay on line 2"
assert t.lua("return format_buffer(...)", ["sed", "s/[[:space:]]*$//"]) is False, "nothing changed the second time"
t.set_text("keep me  \n")
assert t.lua("return format_buffer(...)", ["sh", "-c", "echo oops; exit 3"]) is False
assert t.lines == ["keep me  "], "a failing formatter must not touch the buffer"
# %% [task] Linter output to diagnostics
# Write `init_lua()` that defines a global function `lint(cmd)`. It runs the command (a list), parses every output line of the form `file:line:col: message` and sets them as **warnings** for the current buffer in a namespace
# named `mylint`, replacing the previous ones. Lines that do not match are ignored. It returns the number of diagnostics set.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# `vim.api.nvim_create_namespace('mylint')` returns the same id each time. Match each line with `line:match('^[^:]+:(%d+):(%d+): (.*)$')`. Diagnostics are zero-based: `lnum = line - 1`, `col = col - 1`. Setting an empty list clears the old ones.
# %% [solution]
def init_lua():
    return """
function _G.lint(cmd)
  local ns = vim.api.nvim_create_namespace('mylint')
  local res = vim.system(cmd, { text = true }):wait()
  local list = {}
  for _, line in ipairs(vim.split(res.stdout or '', '\\n', { plain = true })) do
    local l, c, msg = line:match('^[^:]+:(%d+):(%d+): (.*)$')
    if l then
      list[#list + 1] = { lnum = tonumber(l) - 1, col = tonumber(c) - 1, message = msg, severity = vim.diagnostic.severity.WARN }
    end
  end
  vim.diagnostic.set(ns, 0, list)
  return #list
end
"""
# %% [check]
import nexus_lab
t = nexus_lab.Nvim("one\ntwo\nthree\n", config={"init.lua": init_lua()})
n = t.lua("return lint(...)", ["printf", "x.txt:1:3: bad\\nx.txt:3:1: worse\\nnoise\\n"])
assert n == 2, f"Got {n}"
got = t.lua("local d = vim.diagnostic.get(0); table.sort(d, function(a, b) return a.lnum < b.lnum end); return vim.tbl_map(function(x) return { x.lnum, x.col, x.message, x.severity } end, d)")
assert got == [[0, 2, "bad", 2], [2, 0, "worse", 2]], f"Got {got}"
assert t.lua("return lint(...)", ["printf", ""]) == 0
assert t.lua("return #vim.diagnostic.get(0)") == 0, "running the linter again must replace the old results"
