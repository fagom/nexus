### What this is about
Where yanked, deleted and changed text goes. You use the default register, register `0`, named registers and the black hole, and check the results in a real headless Neovim.

### What you need to know
- A delete, change or yank stores the text in the default register `""`, and `p` pastes it. A yank also fills register `0`, which deletes never touch.
- `"{name}` picks a register: `"ayy` yanks a line into `a`, `"ap` pastes it. A capital name appends: `"Ayy`.
- `"_` is the black hole: `"_dd` deletes and changes no register.
- `e.reg("a")` reads a register in the lab. Linewise registers end with a newline.

### What you'll do
Run the cells to see which registers each command fills. Then do the tasks: paste one yanked word over two words, collect two lines into a register, and delete a line without losing what you copied.

## Task 1
Write `keys()` for the lines `old`, `new`, `old`. Yank `new` once, and replace **both** `old` words with it. At most 20 keys.

## Task 2
Write `keys()` for the lines `a`, `b`, `c`. Without changing the text, collect line 1 and then line 3 into register `a`, so that it holds `a` and `c` as lines.

## Task 3
Write `keys()` for the lines `keep`, `junk`, `target`. Copy `keep`, delete `junk` without losing the copy, and paste `keep` below `target`. The result is `keep`, `target`, `keep`. At most 9 keys.
