### What this is about
Keys that make a typing burst faster without leaving Insert mode: completion, deleting by word, one Normal-mode command with `Ctrl-o`, digraphs and abbreviations. You try them in a real headless Neovim.

### What you need to know
- `Ctrl-w` deletes the word before the cursor, `Ctrl-u` everything before it on the line.
- `Ctrl-n` and `Ctrl-p` complete the word being typed from words in open buffers. `Ctrl-x` followed by `Ctrl-f` or `Ctrl-l` completes file names or lines.
- `Ctrl-o` runs one Normal-mode command (`Ctrl-o 0` jumps to the line start) and returns to Insert mode. It ends the current insert, so `u` and `.` apply only to what follows.
- `Ctrl-k e :` inserts a digraph (ë). `:iabbrev teh the` expands `teh` to `the` when you type a space after it.

### What you'll do
Run the cells to complete, delete, jump and expand while typing. Then do the tasks: complete a word, fix a typo with `Ctrl-w`, and edit in a single Insert session with `Ctrl-o`.

## Task 1
Write `keys()` for the buffer `internationalization`, `interface` and an empty third line, cursor on line 1. Go to the empty line and type `interface` by typing `inter` and completing it. At most 12 keys.

## Task 2
Write `keys()` for the line `hello wrold`. Go to the end of the line, delete the last word **while in Insert mode** and type it again, so the line reads `hello world`.

## Task 3
Write `keys()` for an empty buffer. Type `hello world`, then without leaving Insert mode jump to the start of the line and type `# `, giving `# hello world`. The only `<Esc>` is the last key.
