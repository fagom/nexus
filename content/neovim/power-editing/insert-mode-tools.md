## Insert mode is not only typing

Earlier lessons said: keep Insert sessions short. These keys are the exceptions that make a short session even shorter.

## Editing as you type

`Ctrl-w` removes the word before the cursor, `Ctrl-u` the text before the cursor on the line, `Ctrl-h` one character. `Ctrl-t` and `Ctrl-d` indent and unindent the line. `Ctrl-r {reg}` inserts a register.

## Completion

`Ctrl-n` completes with the next matching word from the files you have open and `Ctrl-p` with the previous one. Press it again to cycle. `Ctrl-x` is a prefix for particular kinds: `Ctrl-x Ctrl-f` file names, `Ctrl-x Ctrl-l` lines, `Ctrl-x Ctrl-o` language-aware, `Ctrl-x Ctrl-k` dictionary.

## One command without leaving

`Ctrl-o` runs one Normal-mode command and returns to Insert mode. Digraphs (`Ctrl-k`) and `Ctrl-v` with a number insert characters that are not on the keyboard.
