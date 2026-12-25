---
title: Seeing sentences instead of letters
level: intermediate
minutes: 11
summary: "Whoever doesn't speak a language sees only characters on a page. Whoever does sees sentences, subject, object. For decades, editors only saw characters. Tree-sitter teaches them grammar: your code becomes a tree. Highlighting's only the beginning. The interesting thing is that you can ask the tree questions."
outcomes:
  - Explain what a syntax tree is
  - Look at the tree of a file
  - Write a simple query
  - Know what tree-sitter can't do
key_points:
  - Patterns see characters, a parser sees structure.
  - "After each key press only the changed part is parsed again."
  - "A query is a piece of tree with gaps."
  - It knows one file and no meaning. For that there's LSP.
  - Highlighting, folding and selecting all use the same tree.
references:
  - {kind: docs, title: "Treesitter integration", url: "https://neovim.io/doc/user/treesitter/", source: Neovim, minutes: 25, why: "Queries, highlighting, and the functions for your own tools."}
  - {kind: docs, title: "Tree-sitter", url: "https://tree-sitter.github.io/tree-sitter/", source: Tree-sitter, minutes: 20, why: "The project itself. Explains the parsers and the query language."}
  - {kind: code, title: "nvim-treesitter", url: "https://github.com/nvim-treesitter/nvim-treesitter", source: nvim-treesitter, minutes: 10, why: "Installs parsers and queries for more than 300 languages. Completely rewritten, older instructions don't fit any more."}
interview:
  - q: What's the difference between tree-sitter and LSP?
    level: intermediate
    a: "Tree-sitter's a parser in the editor. It knows the structure of one file, immediately and even with syntax errors, that's enough for highlighting, folding, text objects. A language server's a separate program that understands the project, so types, definitions in other files, errors. Rule of thumb: the form of the code from tree-sitter, the meaning from the LSP."
  - q: Why isn't a regular expression enough for highlighting?
    level: intermediate
    a: "Regular expressions can't count nesting, such as an f-string that contains code that contains a string again. And they don't know the context, whether a word's a type, a variable or a key. A parser knows it, and an incremental one is quick enough to do it while typing."
---
Look at a page in a language that you can't read. You see characters. Now one in your own language: you don't see letters any more, but **sentences**. "The dog bites the man": who, what, whom.

For 40 years, editors saw code like the first page. "From a quotation mark to the next one: green." That works until somebody writes a quotation mark in a comment.

**Tree-sitter** reads the grammar.

## Text becomes a tree

:::slides
title: "local total = price * 2"
nodes:
  d: note 6,0 variable declaration
  n: note 2,1.7 identifier | total
  e: note 10,1.7 binary expression
  a: note 6.5,3.4 identifier | price
  o: note 10,3.4 *
  b: note 13.5,3.4 number | 2
frames:
  - title: "One line, one node"
    text: "The whole line is a declaration."
    hot: [d]
  - title: "It has parts"
    text: "A name, and an expression as the value."
    links: ["d ~> n: name", "d ~> e: value"]
    hot: [n, e]
  - title: "And they have parts"
    text: "Down to the individual characters. Each node knows where it begins and ends."
    links: ["d -> n: name", "d -> e: value", "e ~> a: left", "e ~> o", "e ~> b: right"]
    hot: [a, o, b]
:::

Look at it yourself: open a Lua file (this parser's supplied) and type **`:InspectTree`**. On the right the tree appears, and if you move in one, the other moves along. That's the best explanation there is.

And it's fast: after a key press, only the piece that's changed is parsed again. Broken code doesn't disturb it either. While typing, code's *always* broken.

:::quiz
questions:
  - q: "You rename a variable. Can tree-sitter make sure that all uses in **other files** go along?"
    options: ["Yes", "No, it only knows the structure of one file. That's what the language server is for", "Only in Lua", "Yes, with a query"]
    answer: 2
    why: "It sees \"a name's here\". It doesn't know that it's the same variable as over there."
  - q: "In your Python file nothing's coloured by tree-sitter. `:checkhealth vim.treesitter` doesn't list Python. What's missing?"
    options: ["A better terminal", "An LSP server", "Colours", "The parser for Python. Neovim only brings a few, nvim-treesitter installs the others"]
    answer: 4
    why: "Supplied: C, Lua, Vimscript, help files, Markdown, queries."
:::

## Asking the tree questions

A **query** is a piece of tree with a gap that you give a name with `@`. "All function names":

```lua
local code = [[
local function total(items) return #items end
local function tax(sum) return sum * 0.18 end
]]
local root = vim.treesitter.get_string_parser(code, 'lua'):parse()[1]:root()
local query = vim.treesitter.query.parse('lua', '(function_declaration name: (_) @name)')
for _, node in query:iter_captures(root, code) do
  local row = node:range()
  print(vim.treesitter.get_node_text(node, code), row + 1)
end
--> total 1
--> tax 2
```

Read it from the inside: *a function declaration, whose field `name` is anything (`_`); remember that as `@name`.*

You can try out queries: in the window of `:InspectTree` press `o`, and the hits light up in the code.

:::compare
title: What's built on it
tabs:
  - label: Highlighting
    text: |
      A file `queries/python/highlights.scm` says which node gets which colour. Switch on: `vim.treesitter.start()`.
  - label: Folding
    text: |
      `foldexpr = 'v:lua.vim.treesitter.foldexpr()'`: functions and blocks instead of indentation.
  - label: Selecting
    text: |
      From 0.12: in visual mode `an` selects the next larger node, `in` the smaller one. Expression, line, block, function: four times `an`.
  - label: Languages in languages
    text: |
      SQL in a Python string, JavaScript in HTML, code in Markdown. Each piece gets its own tree.
:::

:::sort
prompt: "Who can answer that?"
buckets: [Tree-sitter, Language server]
items:
  - {text: "Where does this function begin and end?", into: Tree-sitter, why: "Structure."}
  - {text: "Which type does this variable have?", into: Language server, why: "Meaning."}
  - {text: "Fold all comments", into: Tree-sitter, why: "A type of node."}
  - {text: "Who calls this function?", into: Language server, why: "The whole project."}
  - {text: "Delete the whole argument, comma included", into: Tree-sitter, why: "Text object, for example with nvim-treesitter-textobjects or mini.ai."}
:::

## Setting it up, as of today

```lua
-- Neovim 0.12+, with the plugin nvim-treesitter
require('nvim-treesitter').install({ 'python', 'go', 'typescript' })

vim.api.nvim_create_autocmd('FileType', {
  pattern = { 'python', 'go', 'typescript' },
  callback = function() vim.treesitter.start() end,
})
```

:::note
kind: warning
title: Be careful with old instructions
text: "`require('nvim-treesitter.configs').setup({ highlight = { enable = true } })` is the **old** plugin. The new version's a complete rewrite: it installs parsers and supplies queries, and the switching on is done by Neovim itself. It needs a C compiler and the `tree-sitter` program."
:::

:::order
prompt: "Write your own query"
items:
  - "`:InspectTree`: what's the node called that I want?"
  - "Which parent does it have, and which field is it in?"
  - "Open the query editor with `o` and type it"
  - "Do the right places light up?"
  - "Into a file or into your Lua code"
why: "Nobody knows the node names by heart. They're different for each language too."
:::

:::cards
title: Where else tree-sitter's used
items:
  - {front: "GitHub", back: "Highlighting and \"jump to the definition\" on the website."}
  - {front: "Other editors", back: "Zed, Helix, Emacs. The same parsers."}
  - {front: "Coding agents", back: "To cut files into meaningful pieces and give the model an overview: only the signatures instead of all the text."}
  - {front: "ast-grep", back: "Search and replace by structure on the command line."}
:::

:::video
youtube_id: 09-9LltqWLY
title: "tree-sitter explained"
channel: TJ DeVries
minutes: 15
why: "What tree-sitter is and isn't, by one of the people who built it into Neovim."
:::

:::think
prompt: |
  You want to find all functions in your project that are longer than 50 lines. Would you do that with `:grep`, tree-sitter or the language server? Sketch the way, and say where it might go wrong.
answer: |
  `:grep` can't do it. It finds beginnings (`def `), but "where does it end?" is a question of nesting. With Python you could try indentation, with JavaScript you'd be counting brackets, also in strings and comments.

  The language server knows it: `documentSymbol` returns all functions with a start and an end, per file. That works too, but the server has to be running, and you ask it file by file.

  Tree-sitter's made for this:

  1. A query: `(function_declaration) @f` (in Python `(function_definition) @f`).
  2. For each hit, `local first, _, last = node:range()`, and if `last - first >= 50`, note it.
  3. All files: `vim.fs.find` or `git ls-files`, read each one, `get_string_parser`. No buffer needed.
  4. The results with `vim.fn.setqflist()` into the quickfix list. Now you can walk through them.

  30 lines of Lua. Where it goes wrong:

  - **Nested functions**: the outer one counts the lines of the inner one. Do you want that?
  - **Several node types**: in JavaScript there's `function_declaration`, `arrow_function`, `method_definition`. If you forget one, there's no error, only a list that's too short. So test with a file whose answer you know.
  - A function with 60 lines, 50 of which are a table, isn't a problem. The number's a hint and not a verdict.

  And before you build it: ruff, eslint and similar have such a rule ready-made. The own tool's worth it when you ask something that nobody else has thought of.
:::
