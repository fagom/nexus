## Select, then act

In Visual mode you choose the text first and then press an operator. The shape is the choice you make with the first key: `v` for characters, `V` for lines and `Ctrl-v` for a rectangle. Everything you know about motions and text objects works to stretch the selection.

## Moving around a selection

`o` moves the cursor to the other end of the selection so that you can adjust the start. `gv` selects the previous selection again, which is the way back after you press `Esc` too soon. `Esc` leaves Visual mode.

## Blocks

A block treats text as a grid. `I` types before the left edge on every line, `A` after the right edge, `c` replaces the block, `r` fills it with one character and `d` removes it. Press `$` while selecting and the block extends to the end of each line.

## Numbers

`Ctrl-a` adds one to the number under or after the cursor, `Ctrl-x` subtracts one, and a count changes the amount. In Visual mode, `g Ctrl-a` adds 1 to the first line, 2 to the second, and so on.
