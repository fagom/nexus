## The three objects

A **buffer** is text in memory, a **window** is a viewport onto a buffer, and a **tab page** is a layout of windows. The API gives each a number. `0` always means the current one, so `nvim_buf_get_lines(0, ...)` reads the current buffer and `nvim_win_get_cursor(0)` the current window's cursor.

## Scratch buffers and floating windows

`nvim_create_buf(false, true)` returns an unlisted scratch buffer. Fill it with `nvim_buf_set_lines`, set `buftype=nofile` and `bufhidden=wipe`, and show it with `nvim_open_win`. A window with `relative = 'editor'` floats above the layout, which is how popups, pickers and previews are made.

## Editing by position

`nvim_buf_set_lines` replaces whole lines, `nvim_buf_set_text` replaces a range inside lines. Both are zero-based with an exclusive end, and `-1` means the end of the buffer.
