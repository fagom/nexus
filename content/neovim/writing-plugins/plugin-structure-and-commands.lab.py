# %% [lab] 40 | A small plugin
# %%
import nexus_lab

HELLO = {
    "lua/hello/init.lua": """
local M = {}
M.defaults = { greeting = 'Hello', punctuation = '!' }
M.opts = vim.deepcopy(M.defaults)

function M.setup(opts)
  vim.validate({ greeting = { (opts or {}).greeting, 'string', true }, punctuation = { (opts or {}).punctuation, 'string', true } })
  M.opts = vim.tbl_deep_extend('force', M.defaults, opts or {})
end

function M.greet(name)
  return M.opts.greeting .. ', ' .. name .. M.opts.punctuation
end
return M
""",
    "plugin/hello.lua": """
vim.api.nvim_create_user_command('Hello', function(a)
  local name = a.args ~= '' and a.args or 'world'
  vim.api.nvim_buf_set_lines(0, -1, -1, false, { require('hello').greet(name) })
end, {
  nargs = '?',
  desc = 'Append a greeting',
  complete = function(lead)
    return vim.tbl_filter(function(n) return vim.startswith(n, lead) end, { 'Ada', 'Alan', 'Bob' })
  end,
})
vim.keymap.set('n', '<Plug>(hello-greet)', '<cmd>Hello<cr>', { desc = 'Append a greeting' })
""",
}
e = nexus_lab.Nvim("", config={"init.lua": "", **HELLO})
print("loaded at startup?", e.lua("return package.loaded['hello'] ~= nil"), "| command exists:", e.eval("exists(':Hello')"))
e.cmd("Hello Ada"); print(e.lines, "| loaded now:", e.lua("return package.loaded['hello'] ~= nil"))
# %%
# Options: merge over the defaults, starting from the defaults every time.
e.lua("require('hello').setup({ greeting = 'Hi' })"); print(e.lua("return require('hello').greet('Ada')"))
e.lua("require('hello').setup({ punctuation = '?' })"); print(e.lua("return require('hello').greet('Ada')"), "(the earlier greeting is not kept)")
ok, msg = e.lua("return { pcall(require('hello').setup, { greeting = 5 }) }")
print("bad option accepted?", ok, "| message:", msg.split(": ", 1)[-1])
# %%
# Completion for the command, from the plugin's own function.
print(e.lua("return vim.fn.getcompletion('Hello A', 'cmdline')"), e.lua("return vim.fn.getcompletion('Hello B', 'cmdline')"))
# A <Plug> mapping is an action users can bind to a key of their choice.
e.lua("vim.keymap.set('n', '<leader>h', '<Plug>(hello-greet)', { remap = true })")   # remap = true, or <Plug> would not be expanded
e.set_text(""); e.keys("\\h"); print(e.lines)
# %% [task] The module
# Write `module_source()` returning the text of `lua/hello/init.lua`. It must expose `setup(opts)` and `greet(name)`. The defaults are `greeting = 'Hello'` and `punctuation = '!'`; `greet('Ada')` returns `Hello, Ada!`.
# `setup` merges the options over the defaults with `vim.tbl_deep_extend`, **starting from the defaults each time** (so a second `setup` does not keep options from the first), and works when called with `nil`. `greet` works without any call to `setup`.
# %% [starter]
def module_source():
    return ""
# %% [hint]
# Keep `M.defaults` and a current `M.opts = vim.deepcopy(M.defaults)`. In `setup`: `M.opts = vim.tbl_deep_extend('force', M.defaults, opts or {})`. In `greet`: `M.opts.greeting .. ', ' .. name .. M.opts.punctuation`.
# %% [solution]
def module_source():
    return """
local M = {}
M.defaults = { greeting = 'Hello', punctuation = '!' }
M.opts = vim.deepcopy(M.defaults)

function M.setup(opts)
  M.opts = vim.tbl_deep_extend('force', M.defaults, opts or {})
end

function M.greet(name)
  return M.opts.greeting .. ', ' .. name .. M.opts.punctuation
end

return M
"""
# %% [check]
import nexus_lab
t = nexus_lab.Nvim("x\n", config={"init.lua": "", "lua/hello/init.lua": module_source()})
assert t.lua("return require('hello').greet('Ada')") == "Hello, Ada!", "greet must work without setup"
t.lua("require('hello').setup({ greeting = 'Hi' })")
assert t.lua("return require('hello').greet('Ada')") == "Hi, Ada!"
t.lua("require('hello').setup({ punctuation = '?' })")
assert t.lua("return require('hello').greet('Ada')") == "Hello, Ada?", "each setup must start from the defaults again"
t.lua("require('hello').setup()")
assert t.lua("return require('hello').greet('Ada')") == "Hello, Ada!"
# %% [task] The command
# Write `plugin_source()` returning the text of `plugin/hello.lua`. It defines the user command `:Hello [name]`: it appends the line `require('hello').greet(name)` at the **end** of the current buffer, with `name` defaulting to `world`. Tab completion offers the names `Ada`, `Alan` and `Bob` that start with what is typed.
# The file must not load the `hello` module when Neovim starts, only when the command runs.
# %% [starter]
def plugin_source():
    return ""
# %% [hint]
# `nvim_create_user_command('Hello', function(a) ... end, { nargs = '?', complete = function(lead) ... end })`. Call `require('hello')` **inside** the callback. Append with `vim.api.nvim_buf_set_lines(0, -1, -1, false, { text })`. Filter names with `vim.startswith`.
# %% [solution]
def plugin_source():
    return """
vim.api.nvim_create_user_command('Hello', function(a)
  local name = a.args ~= '' and a.args or 'world'
  vim.api.nvim_buf_set_lines(0, -1, -1, false, { require('hello').greet(name) })
end, {
  nargs = '?',
  desc = 'Append a greeting',
  complete = function(lead)
    return vim.tbl_filter(function(n) return vim.startswith(n, lead) end, { 'Ada', 'Alan', 'Bob' })
  end,
})
"""
# %% [check]
import nexus_lab
MOD = "local M = {}\nfunction M.greet(n) return 'Hello, ' .. n .. '!' end\nreturn M\n"
t = nexus_lab.Nvim("", config={"init.lua": "", "lua/hello/init.lua": MOD, "plugin/hello.lua": plugin_source()})
assert t.lua("return package.loaded['hello']") is None, "the plugin file must not load the module at startup"
t.cmd("Hello Ada")
assert t.lines == ["", "Hello, Ada!"], f"Got {t.lines}"
t.cmd("Hello")
assert t.lines[-1] == "Hello, world!"
assert t.lua("return vim.fn.getcompletion('Hello A', 'cmdline')") == ["Ada", "Alan"]
assert t.lua("return vim.fn.getcompletion('Hello B', 'cmdline')") == ["Bob"]
