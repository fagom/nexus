### What this is about
The grammar of Neovim editing: an operator (delete, change, yank, indent, case) plus a motion or a text object, with an optional count. You send real key sequences to a headless Neovim and check the text that results.

### What you need to know
- `d` deletes, `c` changes (delete, then Insert), `y` yanks (copies), `>` indents, `gU` upper-cases. Doubling an operator (`dd`, `cc`, `yy`) acts on the line.
- A text object works from anywhere inside it: `iw` word, `i"` quotes, `i(` brackets, `it` tag, `ip` paragraph. `i` is the contents, `a` includes the delimiters.
- `dt,` deletes up to a comma, `df,` through it. `t` is exclusive and `f` is inclusive.
- If a text object does not find a pair, move onto the delimiter first with `f(`.

### What you'll do
Run the cells to try the same operator with several motions and objects, undoing each with `u`. Then do the tasks: change a quoted string, empty an argument list, and edit the text of an HTML tag, each within a key budget.

## Task 1
Write `keys()` for the line `say("hello world")` with the cursor at column 1. Make the line `say("bye")` in at most 8 keys.

## Task 2
Write `keys()` for `connect(host, port, timeout)`, cursor at column 1 (before the brackets). Remove everything between the brackets so the line reads `connect()`, in at most 6 keys.

## Task 3
Write `keys()` for a small HTML list with the cursor at line 1, column 1. Change the text of the **second** `<li>` from `two` to `three` and nothing else, in at most 12 keys.
