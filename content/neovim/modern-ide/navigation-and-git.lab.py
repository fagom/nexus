# %% [lab] 40 | Find, compare and see what changed
# %%
import nexus_lab, subprocess

e = nexus_lab.Nvim("one\ntwo\nthree\n", files={"notes.txt": "a\n", "src/deep/target.txt": "found\n", "src/other.lua": "return 1\n"})
# :find searches the 'path' option; ** means every folder below.
e.lua("vim.opt.path:append('**'); vim.cmd.find('target.txt')")
print("opened:", e.lua("return vim.fn.expand('%:p:t')"), "from", e.lua("return vim.fn.expand('%:h')"))
print("globpath:", e.lua("return vim.fn.globpath('.', '**/*.txt', false, true)"))
# %%
# Fuzzy matching: letters in order, best match first.
print(e.lua("return vim.fn.matchfuzzy({ 'src/main.lua', 'README.md', 'src/mail.py', 'docs/make.md' }, 'mai')"))
# %%
# Diff mode: two windows, one comparison.
e = nexus_lab.Nvim("a\nb\nc\n", files={"other.txt": "a\nB\nc\nd\n"})
e.cmd("diffthis"); e.cmd("vsplit other.txt"); e.cmd("diffthis"); e.cmd("wincmd l")   # back to the first file (the right window)
print("this buffer :", e.lines, "| the other file:", e.lua("return vim.api.nvim_buf_get_lines(vim.fn.bufnr('other.txt'), 0, -1, false)"))
e.keys("gg]c"); print("]c moved to line", e.cursor[0])
e.keys("do"); print("after do (obtain the change):", e.lines)
print("vim.diff:", e.lua("return vim.diff('a\\nb\\nc\\n', 'a\\nx\\nc\\n', { result_type = 'indices' })"))
# %%
# Real Git. A repository with one commit and then a change.
def git(*args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=g.dir, check=True, capture_output=True)
g = nexus_lab.Nvim("", files={"f.txt": "one\ntwo\nthree\nfour\n"})
git("init", "-q"); git("add", "f.txt"); git("commit", "-qm", "first")
g.write("f.txt", "one\nTWO\nthree\nfour\nfive\n")
print(g.lua("return vim.system({ 'git', 'diff', '-U0', '--no-color', 'f.txt' }, { text = true }):wait().stdout"))
# %% [task] Fuzzy match
# Write `lua_code()` returning Lua source that starts with `local items, query = ...` and **returns** the items that contain the characters of `query` in order (case-insensitive, not necessarily next to each other),
# shortest item first, ties in alphabetical order.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# Lower-case both. Walk the item once, advancing a position in the query each time the current character equals the next wanted one; it matches if you reach the end of the query. Then `table.sort` with a comparison on `#a`, then on `a`.
# %% [solution]
def lua_code():
    return """
local items, query = ...
local q = query:lower()
local function matches(item)
  local i = 1
  local s = item:lower()
  for j = 1, #s do
    if i <= #q and s:sub(j, j) == q:sub(i, i) then i = i + 1 end
  end
  return i > #q
end
local out = {}
for _, item in ipairs(items) do
  if matches(item) then out[#out + 1] = item end
end
table.sort(out, function(a, b)
  if #a ~= #b then return #a < #b end
  return a < b
end)
return out
"""
# %% [check]
import nexus_lab
t = nexus_lab.nvim("")
items = ["src/main.lua", "README.md", "src/mail.py", "docs/make.md", "MAIN.txt"]
got = t.lua(lua_code(), items, "mai")
assert got == ["MAIN.txt", "src/mail.py", "src/main.lua"], f"Got {got}"
assert t.lua(lua_code(), items, "rdm") == ["README.md"], "letters must appear in order"
assert t.lua(lua_code(), items, "zzz") in ([], {})
# %% [task] Changed lines from git
# Write `lua_code()` returning Lua source that starts with `local file = ...`, runs `git diff -U0 --no-color` on that file with `vim.system`, and **returns** the line numbers (in the new file) of added or changed lines, in order.
# A hunk header `@@ -a,b +c,d @@` covers lines `c` to `c + d - 1`; a missing `,d` means 1; `d = 0` is a pure deletion and covers none.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# Match each line against `^@@ %-%d+,?%d* %+(%d+),?(%d*) @@`. The count is `tonumber(d)` or 1 when `d` is empty, and 0 means no lines. Loop from `c` to `c + count - 1` and collect the numbers.
# %% [solution]
def lua_code():
    return """
local file = ...
local res = vim.system({ 'git', 'diff', '-U0', '--no-color', file }, { text = true }):wait()
local lines = {}
for _, row in ipairs(vim.split(res.stdout, '\\n', { plain = true })) do
  local c, d = row:match('^@@ %-%d+,?%d* %+(%d+),?(%d*) @@')
  if c then
    local count = (d == '') and 1 or tonumber(d)
    for n = tonumber(c), tonumber(c) + count - 1 do lines[#lines + 1] = n end
  end
end
return lines
"""
# %% [check]
import nexus_lab, subprocess
def git(t, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=t.dir, check=True, capture_output=True)
t = nexus_lab.Nvim("", files={"f.txt": "one\ntwo\nthree\nfour\nfive\nsix\n"})
git(t, "init", "-q"); git(t, "add", "f.txt"); git(t, "commit", "-qm", "first")
t.write("f.txt", "one\nTWO\nthree\nfive\nsix\nseven\neight\n")
got = t.lua(lua_code(), "f.txt")
assert got == [2, 6, 7], f"Got {got}"
t.write("f.txt", "one\ntwo\nthree\nfour\nfive\nsix\n")
assert t.lua(lua_code(), "f.txt") in ([], {}), "no changes, no lines"
