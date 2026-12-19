### What this is about
Searching a project and acting on the results: the quickfix list (places), the argument list (files), and folds that hide parts of a file. You use them in a real headless Neovim with real files.

### What you need to know
- `:vimgrep /pattern/ *.py` fills the quickfix list; `vim.fn.getqflist()` returns its entries (`bufnr`, `lnum`, `text`). `:cnext` and `:cprev` walk it, `:cdo {cmd}` runs a command at each entry.
- `:args *.txt` sets the argument list; `:argdo %s/old/new/ge | update` changes every file and writes only those that changed.
- `foldmethod=indent` makes a fold level of indent divided by `shiftwidth` (default 8). `zM` closes all folds. `foldclosed(l)` and `foldclosedend(l)` give a closed fold's range.

### What you'll do
Run the cells to search, step through results, change matches across files and watch indent folds appear. Then do the tasks: list the TODO locations, replace across files, and report the closed folds.

## Task 1
Write `todo_locations(e)`. Search the `.py` files in the working folder for `TODO` and **return** the sorted list of `"file:line"` strings, for example `["a.py:2", "b.py:1"]`. Files that are not `.py` must be ignored.

## Task 2
Write `replace_everywhere(e, old, new)`. In **every** `.txt` file in the working folder, replace each plain-text `old` with `new` and save the files that changed. Files with no match must not be rewritten.

## Task 3
Write `closed_folds(e)`. The code is indented by four spaces. Turn on indent folding with the right `shiftwidth`, close every fold, and **return** a list of `(first_line, last_line)` for each closed fold, in order.
