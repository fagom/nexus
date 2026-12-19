### What this is about
How Neovim holds files: as buffers in memory, shown in windows, arranged in tab pages. You drive a real headless Neovim with `:edit`, `:vsplit` and friends, and read its layout back through the API.

### What you need to know
- A buffer is a loaded file; a window is a view of a buffer; a tab page is a layout of windows. Closing a window does not close its buffer.
- `:e file` opens, `:ls` lists, `:b name` switches, `:bd` removes a buffer from the list. `Ctrl-^` flips to the alternate file.
- `:sp` and `:vsp` split; by default the new window goes above or to the left. `:only` keeps one window.
- `e.cmd("...")` runs an Ex command and returns its output. `e.lua("...")` runs Lua and returns its value.

### What you'll do
Run the cells to open files, split windows and watch `:ls`. Then do the tasks: arrange two files side by side, list the loaded files, and reduce the editor to one window and one buffer.

## Task 1
Write `side_by_side(e, left, right)`. The editor starts with one window. End with **two** windows next to each other, `left` on the left and `right` on the right.

## Task 2
Write `open_files(e)`. **Return** the sorted base names of the files in listed buffers (such as `["a.txt", "b.txt"]`), ignoring buffers with no name.

## Task 3
Write `keep_only(e, name)`. Several files are open in several windows, some with unsaved changes you do not need. Leave **one** window showing `name`, and no other listed buffer.
