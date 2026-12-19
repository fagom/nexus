# %% [task] Harder: a tiny plugin manager
# Write `init_lua()` that defines a global function `lazy_setup(specs)`. `specs` is a list of tables with a `name` (an opt package) and optionally `cmd` (a command name)
# or `ft` (a filetype). A spec with neither is loaded immediately; one with `cmd` loads on the first run of that command and re-runs it; one with `ft` loads once, the first time that filetype appears.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# Loop over `specs`. No trigger: `vim.cmd.packadd(spec.name)`. For `cmd` reuse the stub idea, and for `ft` an autocommand with `once = true`. Write the loading in one local function that each trigger calls.
# %% [solution]
def init_lua():
    return """
function _G.lazy_setup(specs)
  for _, spec in ipairs(specs) do
    local function load() vim.cmd.packadd(spec.name) end
    if spec.cmd then
      vim.api.nvim_create_user_command(spec.cmd, function(o)
        vim.api.nvim_del_user_command(spec.cmd)
        load()
        vim.cmd(spec.cmd .. ' ' .. o.args)
      end, { nargs = '*' })
    elseif spec.ft then
      vim.api.nvim_create_autocmd('FileType', { pattern = spec.ft, once = true, callback = load })
    else
      load()
    end
  end
end
"""
# %% [check]
import nexus_lab
PLUGINS = {
    "site/pack/demo/opt/alpha/plugin/alpha.lua": "vim.g.alpha_loaded = true\nvim.api.nvim_create_user_command('Alpha', function() vim.g.alpha_ran = true end, {})\n",
    "site/pack/demo/opt/beta/plugin/beta.lua": "vim.g.beta_loaded = true\n",
    "site/pack/demo/opt/gamma/plugin/gamma.lua": "vim.g.gamma_loaded = true\n",
}
t = nexus_lab.Nvim("x\n", config={"init.lua": init_lua()}, data=PLUGINS)
t.lua("lazy_setup(...)", [{"name": "alpha", "cmd": "Alpha"}, {"name": "beta", "ft": "markdown"}, {"name": "gamma"}])
loaded = lambda n: bool(t.eval(f"get(g:, '{n}_loaded', 0)"))
assert loaded("gamma") and not loaded("alpha") and not loaded("beta"), "only the plugin without a trigger loads at once"
t.cmd("Alpha")
assert loaded("alpha") and t.eval("g:alpha_ran"), "the command should load the plugin and then run"
assert not loaded("beta")
t.cmd("set filetype=markdown")
assert loaded("beta")
