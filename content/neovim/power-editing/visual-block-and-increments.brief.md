### What this is about
Selecting text first and acting second: characters, lines and rectangular blocks, editing the same columns on many lines at once, and adding to numbers with `Ctrl-a`. You work in a real headless Neovim.

### What you need to know
- `v` selects characters, `V` lines, `Ctrl-v` a rectangle. `o` jumps to the other end, `gv` reselects.
- In block mode `I` inserts at the left edge and `A` after the right edge on every line (copied when you press `Esc`). `$` before `A` appends at the end of each line even when lines differ in length.
- `d`, `c` and `r{char}` act on the whole block.
- `Ctrl-a` adds 1 to the number at or after the cursor. In Visual mode `g Ctrl-a` adds 1, 2, 3 ... to successive lines.

### What you'll do
Run the cells to try blocks on ragged lines and to increment numbers. Then do the tasks: append to the end of ragged lines, delete a column, and number a column.

## Task 1
Write `keys()` for the lines `short`, `longer line`, `mid`, `other` (cursor on line 1). Add `;` at the end of the **first three** lines only, using block mode. At most 8 keys.

## Task 2
Write `keys()` for the lines `name: Asha`, `name: Dev`, `name: Meera`, `name: keep` (cursor on line 1, column 1). Remove the six-character prefix `name: ` from the first three lines with a block. At most 8 keys.

## Task 3
Write `keys()` for four lines each containing `0`. Turn them into `1`, `2`, `3`, `4` with Visual mode and the command that adds an increasing amount per line. At most 5 keys.
