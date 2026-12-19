## Finding things

Inside a project you look for three kinds of thing: a file, a text, and a place you have already been. `:find name` opens a file by name (with `path+=**` it searches every folder below). `:vimgrep` and `:grep` fill the quickfix list. `:ls` and `:b` switch buffers, and `Ctrl-o` jumps back through where you were.

## Fuzzy pickers

A picker plugin shows a list that narrows as you type, scoring candidates by how well the typed letters match in order. The same scoring is available as `vim.fn.matchfuzzy`.

## Diff mode and Git

`:diffthis` marks a window as part of a comparison and highlights differences. Git integrations read `git diff` output to show added, changed and removed lines and to stage individual hunks.
