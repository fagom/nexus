# %% [lab] 30 | Talk to Neovim in Lua
# %%
import nexus_lab

e = nexus_lab.nvim("alpha beta\ngamma\n")
print(e.lua("return vim.fn.toupper('shout')"))         # vim.fn calls a Vimscript function
print(e.lua("return vim.api.nvim_buf_line_count(0)"))  # vim.api is the typed API
print(e.lua("return vim.fn.line('$')"))                # same answer, the Vimscript way
# %%
# Options: vim.o works like :set, vim.bo is local to the buffer, vim.go is global only.
e.lua("vim.o.shiftwidth = 2")
print("o, bo, go:", e.lua("return {vim.o.shiftwidth, vim.bo.shiftwidth, vim.go.shiftwidth}"))
e.lua("vim.bo.expandtab = true")
print("bo vs go :", e.lua("return {vim.bo.expandtab, vim.go.expandtab}"))
# %%
# vim.opt is a richer interface for list-like options.
e.lua("vim.opt.listchars = {tab = '>-', trail = '.'}")
print("listchars:", e.lua("return vim.o.listchars"))
e.lua("vim.opt.formatoptions:remove('t')")
print("formatoptions:", e.lua("return vim.o.formatoptions"))
# %%
# Variables: g is global, b is per buffer. Tables you read from them are copies.
e.lua("vim.g.theme = 'dark'; vim.b.note = 'mine'; vim.g.list = {1, 2}")
print(e.eval("g:theme"), e.eval("b:note"))
e.lua("local l = vim.g.list; l[1] = 99")              # changes a copy only
print("after editing the copy:", e.eval("g:list"))
e.lua("local l = vim.g.list; l[1] = 99; vim.g.list = l")
print("after assigning back  :", e.eval("g:list"))
# %%
# Helpers and errors.
print(e.lua("return vim.split('a,b,c', ',')"))
print(e.lua("return vim.tbl_deep_extend('force', {a = {x = 1}}, {a = {y = 2}})"))
print(e.lua("return vim.iter({1, 2, 3}):map(function(x) return x * 2 end):totable()"))
print(e.lua("local ok, err = pcall(function() error('boom') end); return {ok, err}"))
# %% [task] Set options for one buffer
# Write `lua_code()` returning Lua source that, for the **current buffer only**, sets `shiftwidth` to 2 and turns `expandtab` on, and sets the
# global variable `theme` to `'dark'`. The global option values must stay as they were.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# `vim.bo` is buffer-local, so it leaves `vim.go` alone. `vim.o` would change the global value too. Variables go in `vim.g`.
# %% [solution]
def lua_code():
    return """
vim.bo.shiftwidth = 2
vim.bo.expandtab = true
vim.g.theme = 'dark'
"""
# %% [check]
import nexus_lab
t = nexus_lab.nvim("hello\n")
t.lua(lua_code())
assert t.lua("return vim.bo.shiftwidth") == 2, "shiftwidth in this buffer should be 2"
assert t.lua("return vim.bo.expandtab") is True
assert t.lua("return vim.go.shiftwidth") == 8, "the global shiftwidth must not change: use vim.bo"
assert t.lua("return vim.go.expandtab") is False, "the global expandtab must not change"
assert t.eval("g:theme") == "dark"
# %% [task] Summarise a buffer
# Write `lua_code()` returning Lua source that **returns** a table `{count = N, longest = L}`: the number of lines in the current buffer and the length
# of the longest line. Read the lines with `vim.api.nvim_buf_get_lines`.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# `vim.api.nvim_buf_get_lines(0, 0, -1, false)` returns all the lines of the current buffer as a Lua list. `#line` is the length of a string.
# %% [solution]
def lua_code():
    return """
local lines = vim.api.nvim_buf_get_lines(0, 0, -1, false)
local longest = 0
for _, l in ipairs(lines) do longest = math.max(longest, #l) end
return { count = #lines, longest = longest }
"""
# %% [check]
import nexus_lab
for text, want in (("one\nthree and\nx\n", {"count": 3, "longest": 9}), ("abc\n", {"count": 1, "longest": 3})):
    t = nexus_lab.nvim(text)
    got = t.lua(lua_code())
    assert got == want, f"Got {got}, expected {want}"
