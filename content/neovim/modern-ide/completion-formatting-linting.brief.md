### What this is about
Completion, formatting and linting built from first principles: a `completefunc` that Neovim calls twice, an external formatter run with `vim.system`, and linter output turned into `vim.diagnostic` entries and quickfix items. The labs use real programs (`sed`, `printf`) in a real headless Neovim.

### What you need to know
- `completefunc` is called with `findstart = 1` (return the start column, zero-based) and then with `findstart = 0` and `base` (return a list of candidates). Use `v:lua.name` for a global Lua function; `Ctrl-x Ctrl-u` triggers it.
- `vim.system(cmd, { stdin = text, text = true }):wait()` returns `.code` and `.stdout`. Replace the buffer only if the code is 0 and the text differs; save and restore the view.
- `vim.diagnostic.set(namespace, buffer, list)` takes `{ lnum, col, message, severity }` with zero-based positions. Each source uses its own namespace. `errorformat` with `setqflist` fills the quickfix list.

### What you'll do
Run the cells to complete from a list, expand a snippet, format with `sed`, and turn output into diagnostics and quickfix items. Then do the tasks: a safe `format_buffer`, a `lint` function, and a completion source.

## Task 1
Write `init_lua()` defining a global `format_buffer(cmd)` that pipes the current buffer through the command (a list). If the command exits 0 and the output differs from the buffer, replace the lines, keep the cursor and return `true`; otherwise leave the buffer alone and return `false`.

## Task 2
Write `init_lua()` defining a global `lint(cmd)` that runs the command, parses each `file:line:col: message` output line into a **warning** diagnostic for the current buffer in a namespace named `mylint` (replacing the previous ones), ignores other lines, and returns how many it set.

## Task 3
Write `init_lua()` defining the global `mycomplete(findstart, base)` for `completefunc` (and setting the option) that completes from `function`, `foreach`, `format` and `return`: with `findstart = 1` return the zero-based start of the word before the cursor, and with `findstart = 0` the matching words, sorted.
