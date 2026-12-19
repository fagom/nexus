### What this is about
Extmarks are positions that follow the text and can draw highlights, signs, virtual text and virtual lines. You create them in a namespace, read them back, clear and redraw safely, and build a small picker in a floating window. The labs use real Neovim and read the marks back to check them.

### What you need to know
- `nvim_buf_set_extmark(buf, ns, row, col, opts)` (zero-based). Options: `end_row`/`end_col` with `hl_group`, `sign_text`, `virt_text = { { text, group } }` with `virt_text_pos`, `virt_lines`.
- `nvim_create_namespace(name)` gives your namespace; `nvim_buf_clear_namespace(buf, ns, 0, -1)` removes only your marks. Clear before drawing so that a rerun does not duplicate.
- `nvim_buf_get_extmarks(buf, ns, 0, -1, { details = true })` returns `{ id, row, col, details }` for each mark.

### What you'll do
Run the cells to see marks move when lines are inserted, draw virtual text and signs, and keep namespaces apart. Then do the tasks: highlight every match, add long-line hints, and build a jump list in a float.

## Task 1
Write `lua_code()` returning Lua that starts with `local needle = ...`, highlights every non-overlapping plain-text occurrence of it with an extmark (`hl_group = 'Search'`) in a namespace named `hl_demo` (cleared first), and returns the number of marks.

## Task 2
Write `lua_code()` returning Lua that starts with `local limit = ...` and adds virtual text to the end of every line longer than `limit`, in a namespace named `longlines` (cleared first): a space, the length and ` chars`, with group `WarningMsg` and `virt_text_pos = 'eol'`. Return the number of marks.

## Task 3
Write `lua_code()` returning Lua that lists the lines containing `TODO` as `<line>: <text>` in an entered floating window, with a buffer-local `<CR>` mapping that closes the float and moves the original window's cursor to that line. Return the float's window id.
