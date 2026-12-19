### What this is about
The command line as a language: ranges, line commands (`:d`, `:m`, `:t`, `:sort`), and `:global`, which runs a command on every line matching a pattern. You run real Ex commands in a headless Neovim.

### What you need to know
- An Ex command is `:[range]command`. `%` is every line, `.` the current line, `$` the last, and `5,10` a span.
- `:g/pattern/command` runs a command on every matching line; `:v/pattern/command` on every line that does not match.
- `:m0` moves lines to the top, `:m$` to the bottom, `:t.` copies a line, and `:sort` sorts.
- `^\s*$` matches a blank line, including one with only spaces or tabs.

### What you'll do
Run the cells to move, copy, sort and filter lines and to see what `:g` does. Then do the tasks: delete blank lines, reverse the file with one command, and move imports to the top without changing their order.

## Task 1
Write `keys()` returning an Ex command (ending with `<CR>`) that deletes every line that is empty or contains only spaces and tabs.

## Task 2
Write `keys()` returning one Ex command (ending with `<CR>`) that reverses the order of all lines in the buffer.

## Task 3
Write `keys()` returning one Ex command that moves every line starting with `import` to the top, keeping their original order and the order of the other lines. `:g/import/m0` would reverse the imports.
