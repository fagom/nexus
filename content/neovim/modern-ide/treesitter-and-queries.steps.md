## 1
### Why a tree and not regexes

For most of Vim's history, **syntax highlighting** meant a file of regular expressions: "a double quote starts a string until the next double quote", "the word `function` is a keyword". It is fast to write and always a little wrong. A regular expression sees one line at a time, cannot count nesting, and has no idea that the word after `function` is a *name* while the same word in a string is just text. Highlighting, folding, indenting and "select this function" were all separate guesses.

**Tree-sitter** replaces the guesses with a real parser. It reads the source and builds a **syntax tree**: nested nodes such as `function_declaration`, `parameters`, `block`, `return_statement`, `binary_expression`, `identifier`, where each node knows its type, its parent, its children and exactly which characters it covers. Three properties make it practical in an editor:

- It is **incremental**. After you type a character the parser re-parses only the part of the tree that could have changed, so it keeps up with every keystroke.
- It is **error tolerant**. Code in the middle of being typed is full of mistakes, and the parser still produces a tree for it, with an error node where the mistake is and a sensible tree around it.
- It is **uniform**. Every language comes as a grammar compiled to a small C library, and every grammar answers the same questions the same way, so one editor feature works for all of them.

In the diagram, the second box is your source text, the third is the parser, and the fourth is the tree. Everything else in this lesson is something that reads the fourth box.

#### Parsers in Neovim

Neovim has tree-sitter built in. A parser for a language is a compiled library named `parser/<language>.so` found on the runtimepath. Neovim 0.10 **ships** parsers for C, Lua, Vimscript, vimdoc (the help files), Neovim's own query language, and Markdown. The first lab cell asks for each by name and shows `lua`, `c`, `vim`, `vimdoc`, `query` and `markdown` available and `python` not. Every other language needs its parser installed; the common way is the **nvim-treesitter** plugin, which downloads and compiles grammars (so it needs a C compiler) and also supplies the query files that make them useful. Its installation steps have changed between versions, so follow its README for the version you use.

A grammar and the editor's idea of a file type are different things, so you may need to tell Neovim which parser a filetype uses, with `vim.treesitter.language.register('lua', 'mylua')`. And `:checkhealth vim.treesitter` lists what is installed and whether it loads.

#### Seeing the tree

The best way to learn a language's node names is to look. `:InspectTree` opens a window showing the tree for the current buffer, and moving the cursor in either window highlights the matching node in the other. `:Inspect` shows what highlight groups and captures apply at the cursor. From Lua you can print a node's s-expression with `node:sexpr()`; for the lab's function it begins `(function_declaration name: (identifier) parameters: (parameters ...`. Spend a few minutes with `:InspectTree` on a file you know, because every query you write later depends on those names.

## 2
### Nodes, captures and the API

The Lua API for the tree is small. You get the parser for a buffer, parse it, and take the root:

```lua
local parser = vim.treesitter.get_parser(0, 'lua')   -- buffer 0 = current, language 'lua'
local tree   = parser:parse()[1]                      -- a list of trees; the first is the main one
local root   = tree:root()                            -- the top node
print(root:type())                                    -- 'chunk' for Lua
```

The first lab cell does exactly this and prints `chunk`. A **node** has a handful of methods you will use constantly:

```text
node:type()          its kind: 'function_declaration', 'identifier', 'block' ...
node:parent()        the node around it, or nil at the root
node:child(i)  node:named_child(i)  node:child_count()  node:named_child_count()
node:next_sibling()  node:prev_sibling()
node:range()         start row, start column, end row, end column (zero-based, end exclusive)
node:named()         is it a named node?
vim.treesitter.get_node_text(node, 0)    the source text the node covers
```

The distinction between **named** and **anonymous** nodes matters. Named nodes are the grammar's real constructs (`function_declaration`, `identifier`); anonymous nodes are the literal tokens in them (the keyword `return`, the punctuation `(`). `vim.treesitter.get_node()` returns the smallest *named* node at the cursor, which is why, with the cursor on the word `return`, you get `return_statement` and not the keyword.

#### The node at the cursor and its ancestors

The second lab cell puts the cursor on the `a` in `return a + b` and walks to the root:

```text
identifier, binary_expression, expression_list, return_statement, block, function_declaration, chunk
```

That list is how a tree answers "where am I?". Each step up is a bigger construct, so "the enclosing function" is simply the first ancestor whose type is a function. That is the harder task: walk up with `parent()` until `function_declaration` or `function_definition` (an anonymous function, as in `local mul = function(a, b) ... end`) and return its text, or `nil` when you fall off the top. It is the core of every "select the function", "show the context" and "which method am I in" feature you have seen in an editor.

#### Queries: asking for patterns

Walking by hand is fine for one question. For "every function name in the file" you write a **query**: a pattern in a small language of s-expressions that the engine matches against the tree.

```text
(function_declaration name: (_) @name)
```

Read it as: a `function_declaration` node whose `name` field holds any node (`_` is a wildcard), and *capture* that node as `@name`. Run it like this:

```lua
local query = vim.treesitter.query.parse('lua', '(function_declaration name: (_) @name)')
for _, node in query:iter_captures(root, 0) do
  print(vim.treesitter.get_node_text(node, 0))
end
```

In the lab this returns `add` and `M.sub`: the name of `function M.sub()` is a dotted expression, and the wildcard accepts it. The function assigned to `mul` is a `function_definition` inside an assignment, not a declaration, so the pattern correctly skips it. If you wanted it too, you would write another pattern.

The query language has a few more features worth knowing. **Fields** (`name:`, `parameters:`) pick a child by role. **Predicates** filter: `(#eq? @name "main")`, `(#match? @name "^test_")`. **Alternation** with square brackets matches any of several patterns, **quantifiers** (`*`, `+`, `?`) repeat a child, and a **named capture** can have any name you like. That one language is used for everything the next step lists.

## 3
### What it powers, and its limits

Neovim reads query *files* from `queries/<language>/` directories on the runtimepath. Each file name is a purpose:

```text
highlights.scm   which captures get which highlight group (@keyword, @function, @string ...)
injections.scm   where another language is embedded (SQL in a string, code in a Markdown fence)
folds.scm        which nodes can fold
locals.scm       scopes and definitions, for local highlighting
```

Plugins add more, such as `textobjects.scm` (the nvim-treesitter-textobjects plugin uses it to give you `af` "a function" and `ic` "inner class"), `indents.scm` for indentation, and context displays that pin the signature of the function you are inside.

#### Highlighting

**Highlighting** is a query whose captures name groups. A colour scheme assigns colours to groups such as `@keyword`, `@function`, `@variable`, `@string`, and the same scheme then colours every language. The lab starts the highlighter with `vim.treesitter.start(0, 'lua')` and asks what is at three positions: `local` is a `keyword`, `function` is a `keyword.function` (a more specific name that falls back to `@keyword` if the scheme does not define it), and the function's name carries `variable` and `function`. In your own configuration you turn highlighting on per language with `vim.treesitter.start()` in a `FileType` autocommand, or let the nvim-treesitter plugin do it. `:Inspect` shows the same information for the character under the cursor, including the language suffix (`@keyword.lua`), which is how you debug a colour that is wrong.

Injections are the quiet strength of this design. A Lua file with an embedded Vimscript command, a Markdown file with a fenced Python block, or a string that holds SQL can each be parsed as a second language in its own region and highlighted accordingly.

#### Folding

Folds come from the tree too. Set:

```lua
vim.wo.foldmethod = 'expr'
vim.wo.foldexpr = 'v:lua.vim.treesitter.foldexpr()'
```

and `zM` closes folds at node boundaries. In the lab, after `zM`, the first closed fold runs from line 1 to line 3: the whole `add` function. Compared with the indent folds of the Power Editing module, these follow the language's structure rather than its indentation, so a function with an odd layout still folds properly. Folds are computed lazily; on very large files the cost can be noticeable, in which case fall back to `indent`.

#### What the tree cannot know

The tree is **syntactic**. It knows that `add` is an identifier in the name position of a function declaration, and it knows nothing about what `add` refers to elsewhere, what type it returns, whether it is used, or whether another file defines the same name. Those are *semantic* questions, answered by a **language server**, the next lesson. The two are complementary: tree-sitter is local, fast, offline and uniform; a language server is project-wide, deeper and heavier. Highlighting, folding, text objects and "where am I" use the tree. Rename, find references, type errors and "go to definition" need a server.

A few practical points. A parser and its query files must agree: if you update one without the other you see `Query error ... invalid node type`, which `:checkhealth vim.treesitter` and reinstalling the parser fix. Large generated files can make parsing slow, and an `:InspectTree` on them can freeze the editor, so disable the highlighter for huge buffers. Parsers are native code you download or compile, so treat them like any dependency. And "it looks right" is not "it is right": highlighting survives syntax errors by design, so a clean-looking file can still fail to compile.

In the lab you read the tree from the cursor, run a query for function names, ask what highlight a position has, and fold from the tree. The tasks have you write the query, the walk to the root, and the enclosing-function finder. Together they are the three moves that most tree-sitter plugins are made from: *find the node, walk the tree, capture the pattern*.
