# %% [task] Harder: options that fail loudly
# Write `module_source()` returning a `lua/hello/init.lua` like the first task, but `setup(opts)` must also **reject bad options**: if `greeting` or `punctuation` is present and not a string, raise an error whose message contains the option name; and if `opts` has a key that is not a known option, raise an error whose message contains that key.
# Valid calls, including `setup(nil)`, still work.
# %% [starter]
def module_source():
    return ""
# %% [hint]
# `vim.validate({ greeting = { opts.greeting, 'string', true } })` raises a message such as `greeting: expected string, got number` (the `true` makes it optional). For unknown keys loop over `pairs(opts)` and `error('unknown option: ' .. key)` when `M.defaults[key] == nil`.
# %% [solution]
def module_source():
    return """
local M = {}
M.defaults = { greeting = 'Hello', punctuation = '!' }
M.opts = vim.deepcopy(M.defaults)

function M.setup(opts)
  opts = opts or {}
  for key in pairs(opts) do
    if M.defaults[key] == nil then error('unknown option: ' .. key) end
  end
  vim.validate({
    greeting = { opts.greeting, 'string', true },
    punctuation = { opts.punctuation, 'string', true },
  })
  M.opts = vim.tbl_deep_extend('force', M.defaults, opts)
end

function M.greet(name)
  return M.opts.greeting .. ', ' .. name .. M.opts.punctuation
end

return M
"""
# %% [check]
import nexus_lab
t = nexus_lab.Nvim("x\n", config={"init.lua": "", "lua/hello/init.lua": module_source()})
ok, msg = t.lua("return { pcall(require('hello').setup, { greeting = 5 }) }")
assert ok is False and "greeting" in msg, f"Got {msg!r}"
ok, msg = t.lua("return { pcall(require('hello').setup, { punctuation = {} }) }")
assert ok is False and "punctuation" in msg, f"Got {msg!r}"
ok, msg = t.lua("return { pcall(require('hello').setup, { grating = 'x' }) }")
assert ok is False and "grating" in msg, f"Got {msg!r}"
assert t.lua("return { pcall(require('hello').setup, nil) }")[0] is True
t.lua("require('hello').setup({ greeting = 'Hi' })")
assert t.lua("return require('hello').greet('Ada')") == "Hi, Ada!"
