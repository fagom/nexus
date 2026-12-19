### What this is about
How Neovim separates giving commands from typing text, and how to move between its modes. You run a real, headless Neovim from Python, send it keys and read back what it did.

### What you need to know
- Normal mode is home base: keys are commands. `i`, `a`, `A`, `o` start Insert mode; `Esc` returns.
- `v`, `V` and `Ctrl-v` start Visual mode (characters, lines, a block). `:` starts Command-line mode.
- In a key sequence, special keys are written in angle brackets: `<Esc>`, `<C-v>`.
- `cw` deletes to the end of the word and starts Insert mode, so the text you type replaces the word.

### What you'll do
Run the cells to watch `mode` change as you press keys. Then do the tasks: return the keys that fix a line, replace a word, and comment out lines with a block selection.

## Task 1
Write `keys()` that returns the key sequence adding the missing `)` at the **end** of the line `print('hi'`. The cursor starts at the beginning of line 1. The editor must be back in Normal mode afterwards.

## Task 2
Write `keys()` for the buffer `hello world`, cursor at the start, that changes it to `hello vim`, using one command that replaces a word. Use at most 8 keys.

## Task 3
Write `keys()` that puts `# ` at the start of **each** of three lines, `alpha`, `beta` and `gamma`, in at most 8 keys. Typing the comment on each line would take far more, so use Visual **block** mode.
