## A tree instead of text

Older syntax highlighting matches regular expressions line by line. Tree-sitter runs a real parser for the language and produces a tree: a `function_declaration` node contains a `name` identifier, a `parameters` node and a `block`, and the block contains statements. The parser is incremental, so after an edit only the changed part is re-parsed, and it keeps working on code that does not compile yet.

## Using the tree

`vim.treesitter.get_node()` returns the smallest named node at the cursor. Its `parent()` walks outwards and its `type()` names it. `get_node_text` reads the code a node covers. `:InspectTree` opens a live view of the tree and is the best way to learn the node names of a language.

## Queries

A query is a pattern written in parentheses. `(function_declaration name: (_) @name)` finds every function declaration and captures its name node. Neovim uses queries for highlighting, folds and injections (code in another language inside a string or a Markdown block).
