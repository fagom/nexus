## 1
### Search puts places in a list

A search with `/` finds matches in one buffer. Real projects have hundreds of files, and the question is usually "where in the project is this used?" Neovim answers with the **quickfix list**: a list of *places*, where each place is a file, a line, a column and a bit of text. The first box in the diagram is you, the second is the search, the third is the list, and the fourth is the files the list points into.

#### Filling the list

The two built-in ways to search a project are:

```text
:vimgrep /pattern/ {files}     search with Neovim's own regular expressions
:grep pattern {files}          run an external program (grepprg) and read its output
```

The `{files}` part takes wildcards, and `**` means "any depth of directories". So `:vimgrep /TODO/ **/*.py` searches every Python file under the current directory. The lab uses the simpler `:vimgrep /TODO/ *.py` on a folder with three Python files and a text file; the `.txt` file is not searched because the glob only names `.py` files, which is exactly what the first task asks for.

`:vimgrep` is slower on big projects because it loads each file into a buffer. `:grep` calls an external tool, by default `grep`, and you can point `grepprg` at something faster. A popular choice is ripgrep: `:set grepprg=rg\ --vimgrep` and `:set grepformat=%f:%l:%c:%m`. Both put results in the quickfix list.

Many other things fill the same list: the compiler output from `:make`, the errors from a linter, the references to a symbol from a language server, and the diagnostics from `vim.diagnostic.setqflist()`. Learn the list once and you have the same navigation for all of them.

#### Reading and walking it

```text
:copen          open the quickfix window (a normal buffer listing the places); :cclose closes it
:cnext  :cprev  go to the next or previous place
:cfirst :clast  go to the first or last
:cc 5           go to entry number 5
:colder :cnewer move between the last ten lists, so an old search is not lost
```

In the quickfix window each line is one place, and pressing Enter on a line jumps to it in another window. You can also stay in your code and step through with `:cnext`. After a search finds twenty places, `:cnext` twenty times visits each in order, which is a good way to review every use of a function. People often map `]q` and `[q` to the two commands. Neovim 0.10, the version these labs use, does not define them, so you add them to your configuration.

Reading the list from a script is simple, and the lab does it: `vim.fn.getqflist()` returns one table per entry, with `bufnr` (the buffer), `lnum`, `col` and `text`. `vim.fn.bufname(bufnr)` turns the buffer into a file name. That is how the first task returns `"a.py:2"`-style strings.

#### The location list

The quickfix list is **global**: there is one list for the whole Neovim session (plus a history of earlier ones). The **location list** is a copy of the idea that belongs to one *window*. Its commands start with `l` instead of `c`: `:lvimgrep`, `:lopen`, `:lnext`. It is useful when you want results in two windows at the same time, or when a plugin should not disturb your own quickfix list.

## 2
### Walk the list or run a command over it

Once a list of places exists, you can do two kinds of work with it. You can visit each place and decide by hand, or you can run a command at every place automatically.

#### `:cdo` and `:cfdo`

```text
:cdo {command}     run the command at EACH entry in the quickfix list
:cfdo {command}    run it once for each FILE in the list
```

`:cdo` moves to the first entry, runs the command there, moves to the next, and so on. That is a precise way to change exactly the places that a search found. The classic form is a substitute plus a save:

```text
:vimgrep /TODO/ *.py
:cdo s/TODO/DONE/ | update
```

At each entry the cursor is on the matching line, so `s/TODO/DONE/` applies to *that line*, and `update` writes the file if it changed. The lab does exactly this and prints both files afterwards. Because `:cdo` works per entry, a file with three matches gets the substitute three times (the second and third find nothing left to change on their line, which is fine as long as you do not have an error flag). `:cfdo` runs the command once per file, which is better for whole-file commands like `%s/.../.../ge`, a `:g` command, or a formatter.

#### The argument list

There is another list that gets less attention: the **argument list**, the set of files you named when you started Neovim or set with `:args`. It is a plain list of file names, not of places.

```text
:args *.py             set the argument list to every Python file here
:args **/*.py          ... in all subfolders
:argadd file           add one
:args                  show the list, with the current file in brackets
:next  :prev           go through the files
:argdo {command}       run the command in every file in the list
```

`:argdo` is the tool for **whole-file** changes across many files. The second task is the standard recipe:

```text
:args *.txt
:argdo %s/\Vred/green/ge | update
```

Each file in the list is opened, the substitute runs on every line, and `update` writes the file only if the substitute changed it. The `\V` makes the pattern literal ("very nomagic"), so a word with punctuation in it cannot be misread as a regular expression. The `e` flag matters: without it, a file with no matches produces an error, and `:argdo` **stops at the first error**, leaving the rest of the files untouched. With `e`, a file with no match is simply skipped. That is also why the check in the lab can confirm that a file without any `red` was never rewritten: `update` writes nothing when nothing changed.

#### Other "do" commands

```text
:bufdo {cmd}     in every listed buffer
:windo {cmd}     in every window of this tab page
:tabdo {cmd}     in every tab page
```

`:argdo` and `:cdo` are about files you choose. `:bufdo` is about whatever you happen to have loaded, which is more of a risk, because the set of buffers is less obvious. A common use of `:windo` is `:windo diffthis` to start a diff between two windows.

#### A safe way to do project-wide changes

These commands can change a hundred files in a second, so they deserve a routine:

1. Commit or stash first, so that the diff afterwards shows exactly what the command did.
2. Fill the list, and look at it with `:copen` before running anything.
3. Try the command on one entry or file by hand.
4. Run it, and read `git diff`.

For changes to *code symbols*, a language-aware rename (a later module) is safer than text substitution. For text, configuration and documents, this workflow is fast and predictable.

## 3
### Fold: see the shape of a file

A **fold** hides a range of lines behind a single line. It is the editor's way of letting you read the outline of a long file and open only the part you care about. The fourth box of the diagram is a folded range.

```text
zc    close the fold under the cursor
zo    open it
za    toggle it
zM    close ALL folds         zR    open all folds
zj    move to the start of the next fold   zk   move to the end of the previous one
```

When a fold is closed, it shows one line, with the number of hidden lines, and most commands treat it as a unit: `dd` on a closed fold deletes **all the lines inside**, and `yy` yanks all of them. That can be a surprise or a convenience; look at the line before you press a delete key.

#### Where folds come from

The option `foldmethod` decides how folds are created:

```text
manual    you make them with zf{motion}, e.g. zfap, or :{range}fold
indent    from indentation: deeper lines fold under the less-indented line before
marker    from marks in the text, by default {{{ and }}}
syntax    from the language's syntax rules
expr      from an expression you provide, for example one based on a parser
diff      folds unchanged text in diff mode
```

`indent` is the easiest and works for any language with consistent indentation. It has one trap, which the lab demonstrates and the earlier Q&A explained: the fold level of a line is its indentation divided by **`shiftwidth`**, rounded down. The default `shiftwidth` is 8. Code indented by four spaces has level `4 / 8 = 0`, so nothing folds at all. With `:set shiftwidth=4`, the same code has levels 0 and 1, and the body of each function folds. The lab prints `foldlevel(2)` before and after you change the option, and the harder task requires you to set it.

`marker` is useful for configuration files and for long scripts that you divide into labelled sections with `{{{` and `}}}`. `syntax` works if the filetype defines folds, which only some do. And `expr` lets a function decide; Neovim has a built-in function that bases folds on tree-sitter parsing, which a later module turns on: `foldmethod=expr` with `foldexpr=v:lua.vim.treesitter.foldexpr()`.

#### Controlling how much is folded

`foldlevel` is the depth up to which folds are open. `zM` sets it to 0 (everything closed), `zR` to the maximum (everything open), and `zm` and `zr` step it by one. `foldlevelstart` decides the level when a file is first opened. A common setting is `foldlevelstart=99`, which means "start with everything open", so the folds are there when you want them but do not hide code when you open a file. `foldenable` turns all folds on or off, which `zi` toggles. And `foldminlines` is the smallest fold that can close (a fold of one line cannot hide anything).

#### Reading a fold's state from a script

The harder lab task needs the state of the folds, and Neovim provides it:

```text
foldclosed(l)      the first line of the closed fold containing line l, or -1 if it is open
foldclosedend(l)   the last line of that fold
foldlevel(l)       the fold level of line l
```

Walk down the buffer: at a line `l`, if `foldclosed(l)` is not -1, you have found a closed fold; record `(foldclosed(l), foldclosedend(l))` and skip to the line after its end. With indent folding at `shiftwidth=4`, and the code in the task, that gives `(2, 3)` and `(5, 7)`.

#### Practical advice

Folds are most useful for reading: a long file, a test with many cases, a configuration with many sections. They get in the way when you are editing in the middle of a closed fold or searching for text that is hidden in one (searching opens the fold it lands in, by default). Many people turn them on only for a particular filetype, and rely on `zM` and `zR` to jump between "outline" and "everything".

In the lab you fill the quickfix list from three Python files, read it back as `file:line` pairs, step through it with `:cfirst` and `:cnext`, change the matches with `:cdo`, and run a substitute across the argument list. Then you watch indent folds appear when you correct `shiftwidth`, and read their state back. Between them, these commands turn a project of many files into something you can search, review and change as one body of text.
