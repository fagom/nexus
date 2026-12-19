## Cut, copy and paste in one idea

In Neovim there is no separate clipboard for each command. A **register** is a named place that holds text. Yanking copies text into a register; deleting and changing also copy the removed text there; `p` pastes from one.

## Which register

- `""` is the default: the latest yank, delete or change.
- `"0` is the latest **yank**. Deletes do not touch it.
- `"1` to `"9` hold recent large deletes; `"-` holds small ones.
- `"a` to `"z` are named registers that you choose. A capital letter appends.
- `"_` is the black hole: text sent there is gone and no other register changes.
- `"+` and `"*` are the system clipboard and the selection.

## Characters or lines

A register remembers how its text was captured. `yiw` stores characters, `yy` stores a whole line. `p` puts characters after the cursor and puts a line on a new line below.
