### What this is about
Moving the cursor quickly: by word, line, character, paragraph, file position and matching bracket. You will send motions to a real, headless Neovim and read back where the cursor ended up.

### What you need to know
- `w b e` move by word (punctuation counts as its own word); `W B E` move by space-separated WORD.
- `0 ^ $` go to the start, first non-blank and end of the line. `gg` and `G` go to the first and last line; `G` keeps the column in Neovim.
- `f{c}` lands on the next character `c` on the line; `t{c}` stops just before it; `;` repeats.
- `%` jumps between matching brackets. A count repeats a motion: `3w`, `5j`.

### What you'll do
Run the cells to print the cursor after each motion, comparing `w` with `W`. Then do the tasks: reach a target in a fixed number of keystrokes, which the check counts.

## Task 1
Write `keys()` for the three-line function. From line 1, column 1, put the cursor on the **s** of `subtotal` in the last line (the one starting with `return`) using at most 4 keys.

## Task 2
Write `keys()` that puts the cursor on the **opening** bracket of `(1 + tax)` on the last line, starting from line 1, column 1, in at most 3 keys.

## Task 3
Write `keys()` that puts the cursor on the **closing** bracket of the `sum(...)` call on line 2 in at most 5 keys. A bracket-matching motion makes it short.
