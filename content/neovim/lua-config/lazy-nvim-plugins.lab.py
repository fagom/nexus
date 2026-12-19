# %% [lab] 35 | Packages and lazy loading by hand
# %%
import nexus_lab

PLUGINS = {
    # loaded at startup: it is under pack/<group>/start
    "site/pack/demo/start/eager/plugin/eager.lua": "vim.g.eager_loaded = true\n",
    # waits for :packadd: it is under pack/<group>/opt
    "site/pack/demo/opt/lazyone/plugin/lazyone.lua": """
vim.g.lazyone_loaded = true
vim.api.nvim_create_user_command('LazyOne', function() vim.g.lazyone_ran = (vim.g.lazyone_ran or 0) + 1 end, {})
""",
    "site/pack/demo/opt/lazyone/lua/lazyone/init.lua": "return { setup = function(o) vim.g.lazyone_opts = o end }\n",
}
e = nexus_lab.Nvim("x\n", config={}, data=PLUGINS)
def on_rtp(name):
    return e.lua("local n = ...; for _, p in ipairs(vim.api.nvim_list_runtime_paths()) do if p:find(n, 1, true) then return true end end return false", name)
print("start plugin loaded:", e.eval("get(g:, 'eager_loaded', 0)"), "| opt plugin loaded:", e.eval("get(g:, 'lazyone_loaded', 0)"))
print("on the runtimepath: eager", on_rtp("eager"), "lazyone", on_rtp("lazyone"))
# %%
# :packadd puts an opt package on the runtimepath and sources its plugin/ files.
e.cmd("packadd lazyone")
print("after packadd:", e.eval("get(g:, 'lazyone_loaded', 0)"), on_rtp("lazyone"))
e.cmd("LazyOne"); print("command ran:", e.eval("g:lazyone_ran"))
# %%
# Now the Lua module is findable, and setup(opts) is how most plugins are configured.
e.lua("require('lazyone').setup({ name = 'demo', size = 3 })")
print(e.eval("g:lazyone_opts"))
# %%
# Lazy loading by hand: a stub command that loads the package and then runs the real command.
STUB = """
vim.api.nvim_create_user_command('LazyOne', function(o)
  vim.api.nvim_del_user_command('LazyOne')   -- remove the stub
  vim.cmd.packadd('lazyone')                 -- the plugin defines the real LazyOne
  vim.cmd('LazyOne ' .. o.args)              -- run what the user typed
end, { nargs = '*' })
"""
e = nexus_lab.Nvim("x\n", config={"init.lua": STUB}, data=PLUGINS)
print("at start :", e.eval("get(g:, 'lazyone_loaded', 0)"))
e.cmd("LazyOne"); print("after use:", e.eval("get(g:, 'lazyone_loaded', 0)"), e.eval("g:lazyone_ran"))
# %% [task] Load on the first command
# Write `init_lua()` so that the opt plugin `lazyone` (which defines the command `:LazyOne`) is **not** loaded at startup, but is loaded the first time
# the user runs `:LazyOne`, and that run still does what the command does. After that, `:LazyOne` must be the plugin's real command.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# Define a stub `LazyOne` user command with `nargs = '*'`. In it: delete the stub with `vim.api.nvim_del_user_command`, call `vim.cmd.packadd('lazyone')`, then run the command again.
# %% [solution]
def init_lua():
    return """
vim.api.nvim_create_user_command('LazyOne', function(o)
  vim.api.nvim_del_user_command('LazyOne')
  vim.cmd.packadd('lazyone')
  vim.cmd('LazyOne ' .. o.args)
end, { nargs = '*' })
"""
# %% [check]
import nexus_lab
PLUGINS = {
    "site/pack/demo/opt/lazyone/plugin/lazyone.lua": "vim.g.lazyone_loaded = true\nvim.api.nvim_create_user_command('LazyOne', function() vim.g.lazyone_ran = (vim.g.lazyone_ran or 0) + 1 end, {})\n",
}
t = nexus_lab.Nvim("x\n", config={"init.lua": init_lua()}, data=PLUGINS)
assert t.eval("get(g:, 'lazyone_loaded', 0)") == 0, "the plugin must not load at startup"
t.cmd("LazyOne")
assert t.eval("g:lazyone_loaded") is True or t.eval("g:lazyone_loaded") == 1
assert t.eval("g:lazyone_ran") == 1, "the first run must also execute the command"
t.cmd("LazyOne")
assert t.eval("g:lazyone_ran") == 2
assert "LazyOne" in t.lua("return vim.tbl_keys(vim.api.nvim_get_commands({}))")
# %% [task] Load on a filetype
# Write `init_lua()` so that the opt plugin `lazyone` is loaded the first time a buffer gets the filetype `markdown`, and then `require('lazyone').setup({ name = 'md' })` is called.
# It must load only once, and not for other filetypes.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# `vim.api.nvim_create_autocmd('FileType', { pattern = 'markdown', once = true, callback = function() ... end })`. Inside, `vim.cmd.packadd('lazyone')` then the setup call.
# %% [solution]
def init_lua():
    return """
vim.api.nvim_create_autocmd('FileType', {
  pattern = 'markdown',
  once = true,
  callback = function()
    vim.cmd.packadd('lazyone')
    require('lazyone').setup({ name = 'md' })
  end,
})
"""
# %% [check]
import nexus_lab
PLUGINS = {
    "site/pack/demo/opt/lazyone/plugin/lazyone.lua": "vim.g.lazyone_loaded = true\n",
    "site/pack/demo/opt/lazyone/lua/lazyone/init.lua": "return { setup = function(o) vim.g.lazyone_opts = o; vim.g.setups = (vim.g.setups or 0) + 1 end }\n",
}
t = nexus_lab.Nvim("x\n", config={"init.lua": init_lua()}, data=PLUGINS)
t.cmd("set filetype=python")
assert t.eval("get(g:, 'lazyone_loaded', 0)") == 0, "a python buffer must not load it"
t.cmd("set filetype=markdown")
assert t.eval("g:lazyone_loaded") in (True, 1)
assert t.eval("g:lazyone_opts") == {"name": "md"}
t.cmd("set filetype=text"); t.cmd("set filetype=markdown")
assert t.eval("g:setups") == 1, "setup must run only once"
