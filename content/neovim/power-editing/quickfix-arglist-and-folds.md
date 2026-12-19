## Many files, one command

A search that finds lines in many files gives you a **list of places**. Neovim keeps that list as the **quickfix list**. `:vimgrep /pattern/ **/*.py` searches files with Neovim's own pattern engine, and `:grep` uses an external program. You then walk the list with `:cnext` and `:cprev`, or look at it all with `:copen`.

## Running a command across files

The **argument list** is the set of file names you give Neovim. `:args src/*.py` sets it. `:argdo %s/old/new/ge | update` replaces in every file and saves each that changed. `:cdo` does the same over the quickfix entries (each line), and `:cfdo` once per file.

## Folds

A fold collapses a range of lines. `foldmethod` says where folds come from: `indent` from indentation, `marker` from `{{{` and `}}}`, `syntax` from the language rules, `expr` from your own function, and `manual` from `zf`.
