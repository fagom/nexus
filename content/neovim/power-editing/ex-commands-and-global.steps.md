## 1
### A second language

Everything so far has been **Normal mode**: keys that move a cursor and change the text near it. That is the right tool when your attention is on a particular spot. But some jobs are not about a spot at all. "Delete every blank line." "Put the last three lines at the top." "Sort lines 10 to 30." "Run this text through a shell command." For those you stop thinking about the cursor and think about **lines**, and Neovim has a language for that: the **Ex commands**, typed on the command line after a colon.

The name comes from `ex`, the line editor that Vim grew out of. You never see `ex` as a separate program today, but its commands are still all there, and every `:` you have typed so far (`:w`, `:q`, `:s`, `:e`) is one of them. In the diagram, the second box, `range`, and the third, `command`, are the two ingredients that every Ex command is built from:

```text
:[range]command [arguments]
```

If the range is left out, the command acts on the **current line**. If it is given, the command acts on all the lines in it. That alone makes Ex commands very different from Normal-mode commands: *one* command, typed once, can change a hundred lines.

#### Ranges

A range is made of one or two **addresses**, separated by a comma. An address says "this line", and there are many ways to say it:

```text
12            line number 12
.             the current line
$             the last line in the file
%             every line (shorthand for 1,$)
'a            the line of mark a
'<  '>        the first and last line of the last Visual selection
/foo/         the next line containing foo
?foo?         the previous line containing foo
.+3  $-2      an offset: three lines after the current, two before the last
```

So `:5,10d` deletes lines 5 to 10, `:.,$d` deletes from here to the end of the file, `:%y` yanks the whole buffer, `:'a,'bs/x/y/` substitutes between two marks, and `:/BEGIN/,/END/d` deletes from the next `BEGIN` line to the next `END` line. If you press `:` while in Visual mode, Neovim types `'<,'>` for you, so a selection becomes a range with one keystroke.

Two small facts save a lot of puzzlement. A line number alone is a command: `:42` moves the cursor to line 42, the same as `42G`. And a range with the **semicolon** instead of a comma evaluates the second address *relative to the first*: `:/foo/;+2d` deletes the next `foo` line and the two lines after it.

#### Editing the command line

When you type `:`, the bottom line becomes a tiny editor of its own. A few keys are worth knowing: `Ctrl-b` and `Ctrl-e` go to the start and the end of the command, `Ctrl-w` deletes the previous word, `Ctrl-r Ctrl-w` inserts the word under the cursor, and the up and down arrows walk through earlier commands. For anything longer or trickier, press `q:` to open the **command-line window**, a normal buffer holding your command history. You can edit a past command there with all the Normal-mode skills you have, press Enter to run it, and `@:` repeats the last command later.

## 2
### Move, copy, delete, sort, filter

Here are the line-oriented commands that earn their place in daily work. Every one of them takes a range, so each can be applied to a single line or to a thousand.

```text
:d              delete the lines
:y [reg]        yank them
:pu [reg]       put a register's text on a new line below  (:pu! above)
:m {address}    move the lines below the given line
:t {address}    copy the lines below the given line   (also :co)
:j              join the lines into one
:> and :<       indent and unindent
:normal {keys}  run Normal-mode keys on each line
:sort           sort the lines
```

#### Move and copy

`:m` and `:t` take a **destination address**, which is the line *after which* the lines will land. `:5m0` moves line 5 to the very top (after "line 0", which means before line 1). `:1m$` moves line 1 to the bottom. `:t.` duplicates the current line, just below it, which is a favourite: it does what `yyp` does without touching a register. `:$t0` copies the last line to the top. The lab shows these on a small list so you can see where each line lands.

The beauty of these commands is that they do not move your cursor and do not use the default register. You can reorganise a file with `:m` and `:t` and then continue where you were.

#### Sort

`:sort` sorts the lines in the range, alphabetically by default. Add `!` to reverse it, `n` to sort numerically by the first number on each line, `u` to drop duplicates, `i` to ignore case. A pattern after the flags sorts by what comes *after* the match: `:sort /\d\+ /` ignores a leading number. For example, `:sort u` on a list of names puts them in order and removes repeats, a job that would take a long script in another editor.

#### Filter through a shell command

A very powerful family starts with `!`. `:{range}!command` sends the lines to the shell command as input and **replaces** them with its output. `:%!sort -r` replaces the whole file with the output of `sort -r`. `:5,10!python -m json.tool` reformats lines 5 to 10 as JSON. It lets any program you have installed become an editing command. In Normal mode, `!` followed by a motion does the same: `!ip` then `sort` Enter sorts the paragraph. Two relatives: `:r file` and `:r !command` **read** a file or a command's output into the buffer below the current line, and `:w !command` **sends** lines to a command without changing the buffer (`:w !wc -l` counts them).

#### Delete and join

`:d` deletes, and puts the text in a register like the Normal-mode command does. `:g/^$/d` deletes the empty lines, as you will see. `:j` joins lines, `:2,5j` turns lines 2 to 5 into one, and `:j!` joins without inserting a space. `:>` and `:<` shift lines, and you can repeat the sign for more: `:>>`.

#### Normal mode, from the command line

The bridge between the two languages is `:normal`. It runs the keys you give it as if you had typed them in Normal mode, on each line in the range. `:%normal A;` appends a semicolon to every line. `:2,4normal I// ` prefixes three lines with a comment marker (a trailing space is part of the keys). That is far less fuss than recording a macro when the same few keys apply to each line.

#### The bar

A single command line can hold several commands separated by `|`: `:2,3d | 1t$` does both. The exceptions are the commands that take the **rest of the line** as their argument, which are `:g`, `:normal`, and the filter `:!`. Everything after them belongs to them, so a `|` there does not end the command. That is a feature, as you will see in the next step, and it is a classic source of puzzlement when an extra `| update` does not run when you expected.

## 3
### Run it where the pattern matches

`:substitute` replaces text in a pattern. `:global` is the more general idea behind it: *find the lines, then run any Ex command on each*. The shape is:

```text
:[range]g/{pattern}/{command}
:[range]v/{pattern}/{command}        (or :g!)  lines that do NOT match
```

Without a range, `:g` looks at **every line** in the file (note that this differs from most Ex commands, which default to the current line). The command is any Ex command, and if you omit it, the default is `p`, print, so `:g/TODO/` lists every line containing `TODO` along with its number, which makes it a quick search.

#### How it works

`:g` has two phases, and knowing them explains its behaviour. First it **marks** every line matching the pattern. Then it walks through the marked lines in order and runs the command on each, with the cursor placed on that line. Because the marks are placed first and then followed, a command that deletes or moves lines still works on the right ones: deleting line 5 does not shift the marked lines out from under it. And the whole `:g` is one undo step, so a single `u` reverses everything.

#### Everyday recipes

```text
:g/^$/d                 delete empty lines
:g/^\s*$/d              delete empty or whitespace-only lines (the first task)
:g/TODO/d               delete lines containing TODO
:v/keep/d               delete every line that does NOT contain keep
:g/foo/s//bar/g         on lines with foo, replace foo with bar (empty pattern = last)
:g/pattern/normal @a    run macro a on each matching line
:g/^/m0                 reverse the file (the second task)
:g/foo/t.               duplicate every line containing foo
:g/foo/+1d              delete the line after each match
:g/start/,/end/d        delete each block from start to end
:g/pattern/y A          append every matching line to register a
```

The last one is lovely. Empty register `a` first (`qaq`), then `:g/pattern/y A`, and you have every matching line collected in one register. Paste it in a new buffer and you have a filtered copy of the file. `:g/pattern/t$` copies the matches to the end instead.

#### The reversing trick, explained

`:g/^/m0` matches every line (`^` is the start of every line) and moves each one to the top, so the last line moved ends up first. The file is reversed. That is the second lab task. The same trick explains the surprise in the harder task: `:g/import/m0` moves each import to the top, one after another, which puts them in **reverse** order. The fix is to turn the problem around and move the lines that are *not* imports to the bottom with `:v/^import/m$`: they travel in order, and the imports stay where they are, at the top, in their original order.

#### Choosing among tools

`:g` shines when the *selection* of lines is by pattern and the *action* is a line command. Compare it with the alternatives you already know:

- **`:s`** changes text within lines. `:g` chooses lines and then does anything to them, including `:s`.
- **A macro** is better when the edit depends on position or needs several steps. `:g/pattern/normal @a` combines the two: choose by pattern, edit by macro.
- **`:normal`** with a range is better when you know the line numbers.

#### Safety

`:g` and `:v` act on many lines at once, and the delete forms are easy to mistype. A few habits keep them safe. First run the command without the action, `:g/pattern/`, to see which lines match. Then add the action. Because it is one undo step, you can always press `u`. And since the default range is the whole file, add a range if you only mean part of it: `:10,50g/foo/d`.

In the lab you try each of these on a small buffer and watch the lines change, then write the two commands for the tasks. The checks compare the entire buffer, including lines you were not meant to touch, so the commands have to be exactly right: a `^\s*$` that also removes lines with only a tab, and a `:v` that keeps the relative order of imports and everything else.
