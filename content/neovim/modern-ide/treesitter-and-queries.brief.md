### What this is about
Tree-sitter gives Neovim a real syntax tree of your code. You read the tree from Lua, ask for patterns with queries, and see how highlighting and folding use the same tree. The labs run in real headless Neovim with the Lua parser that ships with it.

### What you need to know
- `vim.treesitter.get_parser(buf, lang):parse()[1]:root()` is the root. `vim.treesitter.get_node()` is the smallest named node at the cursor; `node:parent()`, `node:type()` and `vim.treesitter.get_node_text(node, buf)` walk and read it.
- A query is an s-expression with captures: `(function_declaration name: (_) @name)`. Parse it with `vim.treesitter.query.parse(lang, text)` and loop `query:iter_captures(root, buf)`.
- The tree knows syntax, not meaning. Parsers for other languages come from the nvim-treesitter plugin.

### What you'll do
Run the cells to print the root, the ancestors of a node, query captures, highlight captures and folds. Then do the tasks: list function names with a query, return the path from the cursor to the root, and return the text of the enclosing function.

## Task 1
Write `lua_code()` returning Lua that **returns** the names of the functions declared with `function name(...)` in the current Lua buffer, in order (`function M.sub()` is `M.sub`). Use a query.

## Task 2
Write `lua_code()` returning Lua that **returns** the node types from the node under the cursor up to the root, innermost first.

## Task 3
Write `lua_code()` returning Lua that **returns** the text of the nearest enclosing `function_declaration` or `function_definition` around the cursor, or `nil` outside any function.
