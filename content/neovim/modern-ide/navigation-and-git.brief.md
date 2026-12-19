### What this is about
Getting around a project and seeing what changed. You use `:find` with `**`, fuzzy matching, diff mode (`:diffthis`, `]c`, `do`) and real Git: parsing `git diff -U0` into changed lines and drawing signs with extmarks. The labs create real repositories.

### What you need to know
- `:find name` searches the `path` option (`vim.opt.path:append('**')` for every folder). `vim.fn.matchfuzzy(list, query)` is the built-in fuzzy matcher.
- `:diffthis` in each window starts diff mode; `]c` jumps to the next change, `do` obtains it from the other buffer, `dp` puts it there. `vim.diff(a, b, { result_type = 'indices' })` returns hunks.
- `git diff -U0 --no-color file` prints headers `@@ -a,b +c,d @@`. The new side covers lines `c` to `c + d - 1`; a missing `,d` means 1 and `d = 0` means none.
- `vim.api.nvim_buf_set_extmark(buf, ns, row, col, { sign_text = '+' })` draws a sign (rows are zero-based); `nvim_buf_clear_namespace` removes a namespace's marks.

### What you'll do
Run the cells to find files, fuzzy match, compare buffers, merge a change and read real `git diff` output. Then do the tasks: a fuzzy filter, the changed lines from Git, and signs in the sign column.

## Task 1
Write `lua_code()` returning Lua that starts with `local items, query = ...` and **returns** the items that contain the characters of `query` in order (case-insensitive), shortest item first, ties alphabetical.

## Task 2
Write `lua_code()` returning Lua that starts with `local file = ...`, runs `git diff -U0 --no-color` on it with `vim.system` and **returns** the line numbers (in the new file) of added or changed lines, in order.

## Task 3
Write `lua_code()` returning Lua that starts with `local file = ...`, computes those changed lines and places an extmark with `sign_text = '+'` on each in the current buffer, in a namespace named `hunks`, clearing it first so a second run does not duplicate. It **returns** the number of marks.
