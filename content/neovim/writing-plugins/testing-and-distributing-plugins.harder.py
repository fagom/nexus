# %% [task] Harder: a lazy require
# Write `lua_code()` returning Lua that **returns** a function `lazy_require(name)`. It returns a proxy table that does **not** load the module when created, and loads it (once) the first time any field of the proxy is read. Calling `proxy.fn(...)` must then call the module's `fn`.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# `setmetatable({}, { __index = function(_, key) return require(name)[key] end })`. `require` caches the module, so repeated reads load it only once.
# %% [solution]
def lua_code():
    return """
return function(name)
  return setmetatable({}, {
    __index = function(_, key) return require(name)[key] end,
  })
end
"""
# %% [check]
import nexus_lab
t = nexus_lab.Nvim("x\n", config={"init.lua": "", "lua/heavy.lua": "vim.g.heavy_loads = (vim.g.heavy_loads or 0) + 1\nreturn { add = function(a, b) return a + b end, name = 'heavy' }\n"})
got = t.lua("""
local lazy = assert(loadstring(...))()
local m = lazy('heavy')
local before = vim.g.heavy_loads
local sum = m.add(2, 3)
local again = m.add(4, 5)
local name = m.name
return { before, sum, again, name, vim.g.heavy_loads }
""", lua_code())
assert got[0] is None, "creating the proxy must not load the module"
assert got[1:] == [5, 9, "heavy", 1], f"Got {got}"
