# %% [task] Harder: the enclosing function
# Write `lua_code()` returning Lua source that **returns** the text of the nearest function around the cursor, either a `function_declaration` or an anonymous `function_definition`, or `nil` when the cursor is not inside a function.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# Start at `vim.treesitter.get_node()` and walk up with `parent()` until `node:type()` is one of the two function types, then return `vim.treesitter.get_node_text(node, 0)`. Falling off the top of the tree means no function.
# %% [solution]
def lua_code():
    return """
local node = vim.treesitter.get_node()
while node do
  local kind = node:type()
  if kind == 'function_declaration' or kind == 'function_definition' then
    return vim.treesitter.get_node_text(node, 0)
  end
  node = node:parent()
end
return nil
"""
# %% [check]
import nexus_lab
code = "local function add(a, b)\n  return a + b\nend\n\nlocal mul = function(a, b) return a * b end\n"
t = nexus_lab.nvim(code, ft="lua")
t.cmd("call cursor(2, 10)")
got = t.lua(lua_code())
assert got and got.startswith("local function add") and got.rstrip().endswith("end"), f"Got {got!r}"
t.cmd("call cursor(5, 35)")
got = t.lua(lua_code())
assert got and got.startswith("function(a, b)"), f"Got {got!r}"
t.cmd("call cursor(4, 1)")
assert t.lua(lua_code()) is None, "outside any function the answer is nil"
