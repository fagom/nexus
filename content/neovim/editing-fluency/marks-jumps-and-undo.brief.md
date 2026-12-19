### What this is about
Naming places in a file, going back to where you have been or edited, and using undo as a tree. You work through real marks, jumps and undo states in a headless Neovim.

### What you need to know
- `ma` sets mark `a`. `'a` jumps to its line, `` `a `` to the exact column. `d'a` deletes from here to the marked line.
- `Ctrl-o` and `Ctrl-i` walk the jump list. `g;` and `g,` walk the change list, with `g;` going to older changes each time.
- If you undo and then edit, the undone change stays on a branch. `g-` and `g+` move through text states in time order.
- In the lab, `e.mark("a")` returns `(line, column)` and `e.eval("undotree()")` shows the state numbers.

### What you'll do
Run the cells to set marks, retrace a jump path, step through changes and branch the undo history. Then do the tasks: delete a range using a mark, bring back an undone edit, and return to your first edit with the change list.

## Task 1
Write `keys()` for six lines (`1` to `6`) with the cursor on **line 2**. Delete lines 2 to 4 using a mark: set it, move two lines down, and delete back to it. At most 8 keys.

## Task 2
Write `keys()` for a buffer containing `x`. Append `a`, undo, then append `b`. Then return to `xa` using the undo tree, without typing the `a` edit a second time.

## Task 3
Write `keys()` for four lines, cursor on line 1. Append `!` to line 1, go to the last line and delete its last character, then use the change list to return to the first edit and append `?`. Line 1 becomes `alpha!?`.
