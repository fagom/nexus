## Positions that follow the text

A line number is wrong as soon as a line is inserted above it. An **extmark** is a position the editor adjusts on every edit, so a mark on line 5 is on line 6 after a line is inserted above, and it is removed with the text it was attached to. It lives in a **namespace**, a number you get with `nvim_create_namespace('my-plugin')`, so that your marks are separate from everyone else's.

## What a mark can draw

With `end_row` and `end_col` and an `hl_group` it colours a range. With `sign_text` it shows a sign in the sign column. With `virt_text` it shows text at the end of the line (or inline) that is not in the file, and with `virt_lines` whole extra lines.

## Rebuilding

Because decoration is derived from the text, plugins recompute it when the text changes: clear the namespace, then set the marks again.
