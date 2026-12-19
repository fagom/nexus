# %% [lab] 35 | Order, caching and timing
# %%
import nexus_lab

CONFIG = {
    "init.lua": "vim.g.order = (vim.g.order or '') .. 'init,'\nvim.g.opts = require('opts').name\n",
    "lua/opts.lua": "return { name = 'opts' }\n",
    "lua/counter.lua": "vim.g.loads = (vim.g.loads or 0) + 1\nreturn {}\n",
    "plugin/early.lua": "vim.g.order = (vim.g.order or '') .. 'plugin,'\n",
    "after/plugin/late.lua": "vim.g.order = (vim.g.order or '') .. 'after,'\n",
    "ftplugin/lua.lua": "vim.bo.shiftwidth = 2\n",
}
DATA = {"site/pack/mine/start/hello/plugin/hello.lua": "vim.g.order = (vim.g.order or '') .. 'package,'\n"}
e = nexus_lab.Nvim("x\n", config=CONFIG, data=DATA)
print("order:", e.eval("g:order"))
# %%
# require runs a module once and caches the result in package.loaded.
e.lua("require('counter'); require('counter')")
print("loads after two requires:", e.eval("g:loads"))
e.lua("package.loaded.counter = nil; require('counter')")
print("loads after clearing the cache:", e.eval("g:loads"))
# %%
# ftplugin files run when a buffer gets that filetype.
print("shiftwidth before:", e.eval("&shiftwidth"))
e.cmd("set filetype=lua"); print("shiftwidth after :", e.eval("&shiftwidth"))
# %%
# pcall turns an error into a value.
print(e.lua("local ok, err = pcall(require, 'does.not.exist'); return {ok, err:sub(1, 36)}"))
# %%
# Timing a require with the high resolution clock.
e.lua("package.loaded.counter = nil; local t0 = vim.uv.hrtime(); require('counter'); vim.g.ms = (vim.uv.hrtime() - t0) / 1e6")
print("counter took less than 50 ms:", e.eval("g:ms") < 50)
# %% [task] A modular configuration
# Write `files()` returning a dict of config files: an `init.lua` that sets the leader to a space and then requires `config.options` and `config.keymaps`;
# `lua/config/options.lua` which sets `shiftwidth` to 2 and `expandtab`; and `lua/config/keymaps.lua` which maps `<C-s>` in Normal mode to write the file.
# %% [starter]
def files():
    return {}
# %% [hint]
# Keys are paths relative to the config directory: `"init.lua"`, `"lua/config/options.lua"`, `"lua/config/keymaps.lua"`. `require('config.options')` finds `lua/config/options.lua`.
# %% [solution]
def files():
    return {
        "init.lua": "vim.g.mapleader = ' '\nrequire('config.options')\nrequire('config.keymaps')\n",
        "lua/config/options.lua": "vim.opt.shiftwidth = 2\nvim.opt.expandtab = true\n",
        "lua/config/keymaps.lua": "vim.keymap.set('n', '<C-s>', '<cmd>write<cr>', { desc = 'Save file' })\n",
    }
# %% [check]
import nexus_lab
f = files()
assert {"init.lua", "lua/config/options.lua", "lua/config/keymaps.lua"} <= set(f), f"Got files {sorted(f)}"
t = nexus_lab.Nvim("x\n", config=f)
assert t.lua("return vim.go.shiftwidth") == 2 and t.lua("return vim.go.expandtab") is True
assert t.lua("return package.loaded['config.options'] ~= nil and package.loaded['config.keymaps'] ~= nil")
info = t.lua("return vim.fn.maparg('<C-s>', 'n', false, true)")
assert info and "write" in info.get("rhs", ""), "Ctrl-s should write the file"
# %% [task] Load defensively
# Write `init_lua()` that loads the modules `good`, `broken` and `missing` (in that order) with `pcall(require, name)`, and stores the names of the ones that failed, in order, in the
# global variable `failed_modules`. Neovim must still start, and `good` must be loaded.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# Build a local list, append each name whose `pcall` returned false, and assign it **once** at the end: `vim.g.failed_modules = failed`. Appending to `vim.g.failed_modules` directly changes a copy.
# %% [solution]
def init_lua():
    return """
local failed = {}
for _, name in ipairs({ 'good', 'broken', 'missing' }) do
  local ok = pcall(require, name)
  if not ok then failed[#failed + 1] = name end
end
vim.g.failed_modules = failed
"""
# %% [check]
import nexus_lab
t = nexus_lab.Nvim("x\n", config={"init.lua": init_lua(), "lua/good.lua": "vim.g.good = true\nreturn {}\n", "lua/broken.lua": "error('this module is broken')\n"})
assert t.eval("get(g:, 'good', 0)") in (True, 1), "good should have loaded"
assert t.eval("g:failed_modules") == ["broken", "missing"], f"Got {t.eval('get(g:, \"failed_modules\", [])')}"
