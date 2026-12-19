## 1
### Buffers, windows and tab pages

Every Neovim plugin, however large, does the same few things: read some text, change some text, and show something to the user. All three go through the **API**, a set of functions named `nvim_*` that are available from Lua as `vim.api.nvim_*`, from any other language over RPC (the Python client in these labs uses exactly the same functions), and from Vimscript. Learning the model once makes every plugin's code readable.

The model has three kinds of object, and the API names each by a number:

- A **buffer** is text in memory: a file you opened, a scratch list, a terminal. It has lines, options, a name, variables and marks. The lab starts with `nvim_list_bufs()` returning `[1]`.
- A **window** is a viewport onto a buffer: it has a cursor, a size and a position, and its own options (`wrap`, `number`). There can be several windows on one buffer. `nvim_list_wins()` returns `[1000]` in the lab, because window ids start at 1000.
- A **tab page** is a layout of windows.

`0` always means "the current one". `nvim_buf_get_lines(0, ...)` reads the current buffer, and `nvim_win_get_cursor(0)` the current window's cursor. The functions to move between objects are what you would expect: `nvim_get_current_buf()`, `nvim_get_current_win()`, `nvim_win_get_buf(win)`, `nvim_set_current_win(win)`. An id can become invalid when its object goes away, so long-lived plugin state should check `nvim_buf_is_valid(buf)` and `nvim_win_is_valid(win)` before using a stored id; the check for the harder task does exactly this to confirm that the float was closed.

Options and variables are available through tables: `vim.bo[buf].modifiable`, `vim.wo[win].wrap`, `vim.b[buf].name`. They are the same `vim.bo` and `vim.wo` of the first lesson, now indexed by an object so that you can set an option on a buffer that is not the current one.

#### Why the API and not `:normal`

You could change text by replaying keys, `vim.cmd('normal! ...')`, and for one-off scripts that is fine. For a plugin it is the wrong tool. `:normal` depends on the cursor, the mode, and (unless you use `normal!`) the user's mappings; it moves the cursor; it clobbers registers; and it is slow. API calls say precisely which text to read or write, do not move the cursor unless you ask, and do not touch registers. They are also what the editor itself uses.

## 2
### Lines, text ranges and scratch windows

#### Reading and writing lines

```lua
vim.api.nvim_buf_get_lines(buf, start, end_, strict)          -- a list of strings
vim.api.nvim_buf_set_lines(buf, start, end_, strict, lines)
```

The numbers are **zero-based, with an exclusive end**, and `-1` means "the end". `nvim_buf_get_lines(0, 0, 2, false)` returns the first two lines, and `(0, -2, -1, false)` returns the last. `set_lines` *replaces* the range `start..end_` with the new list, which makes it do several jobs: replace (`1, 2` swaps line 2 for the new lines, as the lab shows with `BETA` and `beta two`), insert (`start == end_`: `(0, 0, 0, false, {'x'})` inserts before line 1), append (`-1, -1`) and delete (`lines = {}`). The `strict` flag decides whether an out-of-range index is an error; use `false` unless you want the error.

#### Editing inside a line

```lua
vim.api.nvim_buf_set_text(buf, start_row, start_col, end_row, end_col, replacement)
```

This replaces the text between two positions, with the same zero-based, exclusive-end convention for columns. Columns are **byte** offsets, which matters for non-ASCII text. In the lab, `set_text(0, 0, 1, 0, 3, {'LPH'})` on `alpha` replaces the two characters `lp` (columns 1 and 2) with `LPH`, giving `aLPHha`. Inserting is a replace with an empty range: `start == end`.

The task "quote the word under the cursor" shows the trap that catches everyone once. You insert a quote after the word *and* before it. If you insert the opening quote first, every column after it shifts by one, and the closing position you computed is wrong. So edit from the **end of the line backwards**: the closing quote first (its column is unaffected by anything earlier), then the opening one. The lab prints the same effect with `say <hello> there`. The check also tries a cursor on a space, which must change nothing, and a word at the very end of the line.

Two more helpers: `vim.api.nvim_get_current_line()` and `nvim_set_current_line(text)` for the cursor line, and `nvim_buf_get_text` for a range. If the buffer is not `modifiable` these edits raise an error, so plugins that make read-only views flip the option around their own updates.

#### A scratch buffer and a floating window

The standard way to show something is a **scratch buffer** in a **floating window**:

```lua
local buf = vim.api.nvim_create_buf(false, true)      -- (listed = false, scratch = true)
vim.api.nvim_buf_set_lines(buf, 0, -1, false, lines)
vim.bo[buf].modifiable = false
vim.bo[buf].bufhidden = 'wipe'                         -- delete the buffer when it is hidden
local win = vim.api.nvim_open_win(buf, false, {
  relative = 'editor', width = 30, height = #lines,
  row = 3, col = 10, style = 'minimal', border = 'rounded',
})
```

`nvim_create_buf(false, true)` gives an unlisted buffer that is not tied to a file (`buftype=nofile`, which the lab prints, and `buflisted` false). Its `bufhidden` is `hide` by default, so set it to `wipe` for a buffer that should disappear when its window closes; otherwise they pile up. `nvim_open_win(buf, enter, config)` opens the window; `enter` says whether to move the cursor into it. A window floats when `relative` is set to `'editor'` (positions are screen cells), `'win'` (relative to a window), `'cursor'` (relative to the cursor) or `'mouse'`. `style = 'minimal'` turns off line numbers and other chrome, and `border` takes `'single'`, `'double'`, `'rounded'` and others. Other useful fields are `title`, `focusable` and `zindex`. `nvim_win_get_config(win)` reads the config back, which is what the check does to confirm the window is floating, 30 wide and as tall as the text.

The first task asks you to centre such a window. The editor's size is `vim.o.columns` by `vim.o.lines` (80 by 24 in the headless lab), so the top-left corner of a window `w` wide and `h` tall is at row `floor((lines - h) / 2)` and column `floor((columns - w) / 2)`. Real plugins also account for the command line and the border, but the idea is that: compute from the editor's size and the content's size.

#### Interactive floats

A float can be interactive. Enter it (`enter = true`), give its buffer **buffer-local mappings** (`vim.keymap.set('n', '<CR>', fn, { buffer = buf })`), and you have a menu, a picker or a preview. The mapping reads the current line, closes the window with `nvim_win_close(win, true)`, and acts. That is the harder task of the next lesson, and nearly every picker plugin is a variation on it.

## 3
### nvim_buf_attach and conventions

Sometimes a plugin needs to know that a buffer changed. You could poll, or react to autocommands such as `TextChanged`, but the precise tool is **`nvim_buf_attach`**:

```lua
vim.api.nvim_buf_attach(buf, false, {
  on_lines = function(_, bufnr, changedtick, first, last_old, last_new, bytecount)
    -- called after lines first..last_old changed; they are now first..last_new
  end,
  on_detach = function(_, bufnr) end,
})
```

`on_lines` is called after every change to the buffer's lines, including changes you make yourself through the API, with the range that changed. It is how decoration plugins keep marks in sync and how a plugin that mirrors a buffer (a live preview, a collaborative editor) stays up to date. Returning `true` from a callback **detaches** it, which the lab and the harder task use: the callback counts changes and returns `true` once it has seen enough, so later edits are not counted. The harder task's check makes six edits with a limit of three and expects exactly three.

Three cautions. First, `on_lines` runs **inside** the change, so Neovim forbids you from modifying the buffer in it (you would get an error about the text being locked); to react with an edit, defer with `vim.schedule`. Second, it runs on **every** change, including each keystroke in Insert mode, so keep it very cheap: record that something changed and do the real work later, in a debounced function (the last lesson builds one). Third, an attachment is per buffer and must be removed when the buffer is closed, which is what `on_detach` and the `true` return are for.

#### Conventions that make plugin code correct

A handful of habits prevent most bugs:

- **Zero-based positions in the API, one-based in Lua lists and in `vim.fn`.** Convert at the boundary, in one place, and name variables so that you can see which you hold (`row0`, `lnum`).
- **Check validity before use** (`nvim_buf_is_valid`), because the user can close a buffer or window between your callback being scheduled and running.
- **Do not move the user's cursor or change their registers, options and mappings** unless that is the purpose of the plugin. Save and restore what you must change (`vim.fn.winsaveview()`), and prefer buffer-local and window-local options and mappings over global ones.
- **Clean up.** Close windows you opened, wipe scratch buffers, detach callbacks, and delete autocommand groups on teardown.
- **Use the right layer.** The API (`vim.api`) for the editor's objects, `vim.fn` for functions that have no API form, `vim.cmd` for Ex commands, and `vim.keymap`, `vim.opt` and `vim.bo` for the conveniences.

In the lab you do each of these: read and replace lines, replace a column range, build a floating message window, and watch a buffer. In the tasks you centre a window and set its buffer options exactly, quote a word with two precisely ordered edits, and detach a watcher after a limit. Every check reads the result back through the same API, so the lesson is testing itself the way a plugin author would.
