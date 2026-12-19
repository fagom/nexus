# %% [task] Harder: signs in the sign column
# Write `lua_code()` returning Lua source that starts with `local file = ...`, computes the added or changed line numbers of that file with `git diff -U0` (as above) and places an extmark with `sign_text = '+'` on each of them in the current buffer,
# in a namespace named `hunks`, clearing the namespace first so that running it again does not duplicate. It **returns** the number of marks.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# `vim.api.nvim_buf_clear_namespace(0, ns, 0, -1)` first. Then `vim.api.nvim_buf_set_extmark(0, ns, lnum - 1, 0, { sign_text = '+' })` for each changed line (extmark rows are zero-based).
# %% [solution]
def lua_code():
    return """
local file = ...
local ns = vim.api.nvim_create_namespace('hunks')
vim.api.nvim_buf_clear_namespace(0, ns, 0, -1)
local res = vim.system({ 'git', 'diff', '-U0', '--no-color', file }, { text = true }):wait()
local count = 0
for _, row in ipairs(vim.split(res.stdout, '\\n', { plain = true })) do
  local c, d = row:match('^@@ %-%d+,?%d* %+(%d+),?(%d*) @@')
  if c then
    local n = (d == '') and 1 or tonumber(d)
    for l = tonumber(c), tonumber(c) + n - 1 do
      vim.api.nvim_buf_set_extmark(0, ns, l - 1, 0, { sign_text = '+' })
      count = count + 1
    end
  end
end
return count
"""
# %% [check]
import nexus_lab, subprocess
def git(t, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=t.dir, check=True, capture_output=True)
t = nexus_lab.Nvim("", files={"f.txt": "one\ntwo\nthree\nfour\n"})
git(t, "init", "-q"); git(t, "add", "f.txt"); git(t, "commit", "-qm", "first")
t.write("f.txt", "one\nTWO\nthree\nfour\nfive\n")
t.cmd("edit f.txt")
assert t.lua(lua_code(), "f.txt") == 2
assert t.lua(lua_code(), "f.txt") == 2, "running it twice must not duplicate the marks"
rows = t.lua("local ns = vim.api.nvim_create_namespace('hunks'); local m = vim.api.nvim_buf_get_extmarks(0, ns, 0, -1, { details = true }); local r = {}; for _, x in ipairs(m) do r[#r + 1] = { x[2], x[4].sign_text } end; return r")
assert [r[0] for r in rows] == [1, 4], f"Got rows {rows}"
assert all(r[1].strip() == "+" for r in rows), f"Got signs {rows}"
