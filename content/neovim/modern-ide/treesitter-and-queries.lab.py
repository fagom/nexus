# %% [lab] 35 | Read code as a tree
# %%
import nexus_lab

CODE = """local function add(a, b)
  return a + b
end

function M.sub(a, b)
  return a - b
end

local mul = function(a, b) return a * b end
"""
e = nexus_lab.nvim(CODE, ft="lua")
print("root node:", e.lua("return vim.treesitter.get_parser(0, 'lua'):parse()[1]:root():type()"))
# Which parsers does this Neovim ship? The others come from a plugin.
for lang in ("lua", "c", "vim", "vimdoc", "query", "markdown", "python"):
    print(f"  {lang:9}", e.lua("return (pcall(vim.treesitter.language.add, ...))", lang))
# %%
# The node under the cursor, and its ancestors up to the root.
e.cmd("call cursor(2, 10)")
print(e.lua("""
local node, path = vim.treesitter.get_node(), {}
while node do path[#path + 1] = node:type(); node = node:parent() end
return path
"""))
print("text of the node:", repr(e.lua("return vim.treesitter.get_node_text(vim.treesitter.get_node(), 0)")))
# %%
# A query with a capture. (_) matches any node in the name position.
print(e.lua("""
local query = vim.treesitter.query.parse('lua', '(function_declaration name: (_) @name)')
local root = vim.treesitter.get_parser(0, 'lua'):parse()[1]:root()
local names = {}
for _, node in query:iter_captures(root, 0) do names[#names + 1] = vim.treesitter.get_node_text(node, 0) end
return names
"""))
# %%
# Highlighting is a query over the tree. Start it for the buffer, then ask what is at a position.
e.lua("vim.treesitter.start(0, 'lua')")
for name, col in (("local", 0), ("function", 6), ("add", 15)):
    print(f"{name:9}", e.lua("local out = {}; for _, c in ipairs(vim.treesitter.get_captures_at_pos(0, 0, ...)) do out[#out + 1] = c.capture end; return out", col))
# %%
# Folds computed from the tree: close everything and see what folded.
e.lua("vim.wo.foldmethod = 'expr'; vim.wo.foldexpr = 'v:lua.vim.treesitter.foldexpr()'")
e.cmd("normal! zM")
print("first fold:", e.eval("foldclosed(1)"), "to", e.eval("foldclosedend(1)"))
# %% [task] Function names
# Write `lua_code()` returning Lua source that **returns** the names of the functions declared with `function name(...)` in the current Lua buffer, in order, as a list of strings.
# `function M.sub()` has the name `M.sub`. Use a query: `(function_declaration name: (_) @name)`.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# Parse a query with `vim.treesitter.query.parse('lua', ...)`, get the root with `vim.treesitter.get_parser(0, 'lua'):parse()[1]:root()`, loop over `query:iter_captures(root, 0)` and read each node with `vim.treesitter.get_node_text(node, 0)`.
# %% [solution]
def lua_code():
    return """
local query = vim.treesitter.query.parse('lua', '(function_declaration name: (_) @name)')
local root = vim.treesitter.get_parser(0, 'lua'):parse()[1]:root()
local names = {}
for _, node in query:iter_captures(root, 0) do
  names[#names + 1] = vim.treesitter.get_node_text(node, 0)
end
return names
"""
# %% [check]
import nexus_lab
code = "local function add(a, b)\n  return a + b\nend\n\nfunction M.sub(a, b)\n  return a - b\nend\n\nlocal mul = function(a, b) return a * b end\n"
t = nexus_lab.nvim(code, ft="lua")
assert t.lua(lua_code()) == ["add", "M.sub"], f"Got {t.lua(lua_code())}"
t2 = nexus_lab.nvim("local x = 1\n", ft="lua")
assert t2.lua(lua_code()) in ([], {}, None), "a buffer with no function should give an empty list"
# %% [task] The path to the root
# Write `lua_code()` returning Lua source that **returns** the node types from the node under the cursor up to the root, as a list, innermost first.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# `vim.treesitter.get_node()` is the node under the cursor. Loop with `node = node:parent()` until it is nil, collecting `node:type()`.
# %% [solution]
def lua_code():
    return """
local node, path = vim.treesitter.get_node(), {}
while node do
  path[#path + 1] = node:type()
  node = node:parent()
end
return path
"""
# %% [check]
import nexus_lab
code = "local function add(a, b)\n  return a + b\nend\n"
t = nexus_lab.nvim(code, ft="lua")
t.cmd("call cursor(2, 10)")
got = t.lua(lua_code())
assert got[0] == "identifier" and got[-1] == "chunk", f"Got {got}"
assert "function_declaration" in got and "return_statement" in got, f"Got {got}"
t.cmd("call cursor(1, 1)")
got = t.lua(lua_code())
assert got[-1] == "chunk" and len(got) >= 2
