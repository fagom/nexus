## Marks

`m{a-z}` sets a mark in the current buffer. `'{a-z}` jumps to the start of its line and `` `{a-z} `` to the exact spot. `m{A-Z}` sets a **file mark** that jumps to the file as well. Marks are also operator targets: `d'a` deletes from here to the marked line.

## Automatic marks

Neovim sets some for you: `''` is where you were before the last jump, `'.` is the last change, `'^` is where Insert mode last stopped, and `'[` and `']` surround the last yanked or changed text.

## Undo as a tree

`u` and `Ctrl-r` move along one line of history. If you undo and then make a new change, the old future becomes another branch. `g-` and `g+` move to the previous and next text state **in time order**, wherever it is in the tree.
