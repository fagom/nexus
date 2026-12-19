## How the parse is kept current

A language parser from tree-sitter is generated from a grammar and compiled to C. Neovim loads it and keeps one tree per buffer (more than one if the buffer contains other languages through injections). When you edit, Neovim tells the parser what range changed, and the parser reuses the unchanged subtrees, rebuilding only the parts the edit touched. That is what makes it cheap enough to run on every keystroke. The result is a **concrete** syntax tree: it keeps every token, including punctuation, so the text can be recovered exactly, which is why a node's range maps back to the buffer. Where the input does not fit the grammar, the parser inserts `ERROR` or `MISSING` nodes and carries on, and you can query for them (`(ERROR) @err`), which some plugins use to show syntax errors without any compiler.

Because a tree must be rebuilt after a change, any API that reads it needs a current one. `parser:parse()` returns the up-to-date trees (and does the work if needed), which is why the lab calls it before reading nodes. Holding a node across edits is unsafe, since the tree it belongs to may have been replaced; fetch nodes again when you need them.

## Queries and the highlighter

A query is compiled once and run over a range of the tree. For highlighting, the highlighter runs the language's `highlights.scm` over the visible lines only, so the cost depends on the screen, not the file. Captures are mapped to highlight groups by name, trying the most specific first: `@keyword.function.lua`, then `@keyword.function`, then `@keyword`. Colour schemes that define only the general groups still work, and those that define the specific ones look better. Predicates such as `#eq?` and `#match?` are evaluated by Neovim's Lua side, not in the parser, which is why a very complicated query can be slower than its size suggests. Directives such as `#set!` attach metadata (the priority of a highlight, or the language of an injection).

## Decisions and trade-offs

**Tree-sitter or the older syntax files.** Tree-sitter gives accurate, structure-aware results and shares work with folding and text objects. Regex syntax files need no parser and no compiler and exist for more obscure formats. Neovim lets you use both, and many setups keep the old syntax as a fallback while a parser is missing.

**Bundled parsers or the nvim-treesitter plugin.** The bundled set costs nothing and is stable but small. The plugin adds dozens of languages and the matching queries, at the price of a build step on each machine (a C compiler, sometimes extra tooling), network access on first use, and version coupling between parser and queries. For a team or a container, pin its versions or pre-build the parsers rather than relying on a first-run download.

**Tree-sitter or a language server for editing features.** Use the tree when the answer lies in the structure of one file and speed matters (text objects, folds, context, "inside which function am I"). Use a server when the answer depends on meaning across files. Combining them is normal: a server renames, the tree highlights.

**Hand-written walks or queries.** A loop with `parent()` is clearer for one-off questions. A query is more concise and often faster for "find all of this shape". For anything repeated across a file, prefer a query; it also survives small changes to the grammar better than hard-coded child indexes.

## How it fails

Typical failures are **a missing parser** (`no parser for 'python' language`; the lab shows the same error through a failed `pcall`), **a mismatch between parser and queries** after an update, **an unknown node type in a query** (a typo, or a name from another grammar version), **expecting an anonymous node from `get_node()`**, **using stale nodes** after an edit, **captures that depend on a language that is not loaded** (the highlighter must be started for that buffer, which is why the lab calls `vim.treesitter.start` before asking for captures at a position), **slow files** (huge minified or generated text) where highlighting and folds lag, and **injected languages without a parser**, which then look unhighlighted. Because the tree is error tolerant, a broken file can still look perfectly highlighted, so do not take colours as proof of correctness.

## In production

In everyday use you rarely write queries; you rely on them. The practical skills are knowing which parsers you have (`:checkhealth vim.treesitter`), reading `:InspectTree` to understand why a text object or colour is what it is, and being able to write a small query for a one-off job such as listing the test functions in a file, collecting the imports, or finding every call to a function. Because the node types of one grammar are close to those of related languages, a query written for one language often needs only small changes for another. For teams, the point of sharing a parser set is that everyone's folds, text objects and highlighting agree; for CI-like uses, tree-sitter is also available as a command-line tool and as libraries in many languages, so the same queries can run outside the editor.

## Interview angles

Likely questions are "what is tree-sitter and why does Neovim use it?", "how is it different from LSP?" and "how would you select the function around the cursor?". Strong answers say that it is an incremental, error-tolerant parser producing a concrete syntax tree; that Neovim uses it for highlighting, folds, text objects and injections; that it knows syntax but not meaning, whereas a language server knows meaning across a project; and that you would find the enclosing function by walking parents from `get_node()` or by a query. A good follow-up is to describe a failure (a parser and queries out of sync, or a highlighter that was never started for a buffer) and how you would diagnose it with `:Inspect`, `:InspectTree` and `:checkhealth`.
