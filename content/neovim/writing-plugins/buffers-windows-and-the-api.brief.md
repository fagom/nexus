### What this is about
The Neovim API is how plugins read and change text and show results. You work with buffers and windows by number, edit text by position, open a scratch buffer in a floating window, and watch a buffer for changes. The labs drive a real headless Neovim.

### What you need to know
- `nvim_buf_get_lines(buf, start, end, strict)` and `nvim_buf_set_lines(buf, start, end, strict, lines)` are zero-based with an exclusive end (`-1` = the end). `nvim_buf_set_text(buf, row, col, end_row, end_col, text)` edits inside lines; edit from the end of the line backwards.
- `nvim_create_buf(false, true)` makes a scratch buffer; `nvim_open_win(buf, enter, { relative = 'editor', width, height, row, col, style = 'minimal' })` makes a floating window. `vim.bo[buf]` and `vim.wo[win]` set options for an object.
- `nvim_buf_attach(buf, false, { on_lines = fn })` calls `fn` on every change; returning `true` detaches it.

### What you'll do
Run the cells to read and replace lines, edit a column range, open a float and watch a buffer. Then do the tasks: a centred floating window, quoting the word under the cursor with two precise edits, and a watcher that detaches itself.

## Task 1
Write `lua_code()` returning Lua that starts with `local lines = ...`, shows `lines` in a scratch (`nofile`, unlisted, `bufhidden=wipe`, not modifiable) buffer inside a floating window centred in the editor, 30 wide and `#lines` tall, and returns `{ buf = buf, win = win }`.

## Task 2
Write `lua_code()` returning Lua that puts a double quote before and after the word under the cursor (letters, digits, underscore) using `nvim_buf_set_text`, and changes nothing if the cursor is not on a word character.

## Task 3
Write `lua_code()` returning Lua that starts with `local limit = ...` and attaches to the current buffer so that each change adds one to `vim.g.changes` (starting from 0), detaching itself after `limit` changes.
