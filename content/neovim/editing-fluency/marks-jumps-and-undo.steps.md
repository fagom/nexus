## 1
### Name a place

You are editing line 40 of a long file and you need to look at the code on line 212, and then come back. You could scroll, or count lines, or search for something near each spot. Neovim gives you a better way: you can **name a position** and jump to it by name.

```text
ma     set mark "a" at the cursor position
'a     jump to the START OF THE LINE of mark a (first non-blank character)
`a     jump to the EXACT position of mark a (line and column)
```

`m` followed by a letter sets a mark. The apostrophe key and the backtick key both take you back, and the difference between them is the one detail to learn. The apostrophe is about *lines*, the backtick about *exact places*. If the cursor was in the middle of a word when you set the mark, `` `a `` puts it back in the middle of that word, and `'a` puts it at the start of the line. In the lab, you can see both: after `3Gma` and moving away, `` `a `` and `'a` print different columns when the mark was not in column 1.

#### Lower-case and upper-case marks

A **lower-case** mark (`a` to `z`) belongs to the current buffer. The same letter in two buffers is two different marks. An **upper-case** mark (`A` to `Z`) is **global**: it remembers the file as well as the position, so `'A` will open that file and jump to the line, wherever you are. People use capital marks for the handful of places they return to all day, such as the entry point of a program, a config file, a test file. Capital marks are saved when you quit and restored the next time you start, so they survive a restart.

#### Marks work as targets

A mark is a position, and positions are what motions are made of. That means a mark can be the target of an operator, just like `w` or `}`. If mark `a` is on line 2 and the cursor is on line 4, then `d'a` deletes lines 2 to 4, and `y'a` yanks them, and `>'a` indents them. This is what the first task in the lab does: it sets a mark on the current line, moves two lines down with `2j`, and deletes back to the mark with `d'a`. With a backtick, ``d`a`` works on characters: it deletes from the mark to the cursor without regard to line boundaries.

#### The automatic marks

You never set these, but they are always there, and a few are very useful:

```text
''  or  ``    where you were before the last jump (toggles between two places)
'.  and `.    the position of the last change
'^  and `^    where Insert mode last stopped (gi jumps there and restarts Insert)
'[  and ']    start and end of the last changed or yanked text
'<  and '>    start and end of the last Visual selection
'"            the position where you last left this file
'0 to '9      the places where you last quit Neovim, newest first
```

`''` is a great one-key undo for a big jump. After `G` or a search or a `%`, pressing two apostrophes takes you straight back. `'[` and `']` are how a command or plugin finds the text you just pasted, and `'<`, `'>` are how `:'<,'>` knows your selection. `gi` is a quiet favourite: you press `Esc`, look around, and then `gi` returns to where you were typing and puts you back in Insert mode.

#### Managing marks

`:marks` lists all the marks with their line, column and a bit of the text. `:marks a` shows one. `:delmarks a` removes mark `a`, `:delmarks a-d` a range, and `:delmarks!` all lower-case marks of the buffer. Marks **follow the text**: if you insert a line above a marked line, the mark moves down with it. If you delete the line, the mark goes. `]'` and `['` jump to the next and previous marked line, which is handy for stepping through marks you have set.

## 2
### Jump list and change list

Marks need you to decide in advance which places are important. Neovim also records two **histories** automatically, so you can go back without having set anything.

#### The jump list

Not every cursor movement is a "jump". The ones that count are the big ones: `G`, `gg`, searches (`/`, `n`, `*`), `%`, paragraph and sentence moves (`{`, `}`, `(`, `)`), screen moves (`H`, `M`, `L`), mark jumps, and opening another file. Each time you do one, Neovim records where you *left*. Small moves like `j`, `w`, `f` are not recorded, and that is deliberate: the list would be full of noise.

```text
Ctrl-o   go back to the previous position in the jump list
Ctrl-i   go forward again   (the same as the Tab key in a terminal)
3 Ctrl-o go back three
:jumps   show the list, with a marker for where you are now
```

This is the browser back and forward button for your cursor. You follow a function call with a search, read it, press `Ctrl-o` and you are exactly where you started. You can walk back a long chain: do `gg`, then `G`, then `4G`, then press `Ctrl-o` twice, and the lab prints each step so you can see the cursor retrace its path. The list belongs to the **window**, holds the last 100 entries, and also tracks which file each jump was in, so `Ctrl-o` can cross files. Neovim's default `jumpoptions=clean` removes entries for buffers you have unloaded.

One practical rule: if you are about to do something exploratory, such as a search to check a name, you do not need to set a mark first. The jump list already has you covered.

#### The change list

A second list remembers **where you edited**:

```text
g;   go to the position of the most recent change, then older ones
g,   go forward again, to newer ones
`.   the position of the very last change (a mark, not a list)
:changes   show the change list
```

The jump list says where you *looked*. The change list says where you *worked*. They are different questions. Imagine you edited a function, went off to read three other files, and now cannot remember where that edit was: `g;` takes you there. Each press moves one change further back, which is what the harder lab task uses. You make an edit on line 1, then another on the last line, and then press `g;` twice to go past the latest one and land on the first. The change list is kept per buffer, and changes close together on the same line are merged into a single entry, so it is not one entry per keystroke.

#### Marks and lists together

A comfortable way to think about them: **the jump list** is "undo for navigation", **the change list** is "bookmarks of my edits, for free", and **marks** are "bookmarks I chose". When you name a place with `m`, you are saying: this one I will want in an hour. When you let the lists do it, you are saying: I will go back right away. Between the three you rarely need to scroll or count lines.

## 3
### The undo tree

Everyone knows undo. In most editors it is a single line of history: you do A, B and C, undo twice to get back to A, and as soon as you type something new, B and C are gone for good. Neovim does not throw them away.

#### Linear undo, first

```text
u        undo the last change
Ctrl-r   redo
U        undo all the changes on the last changed line (and U again to redo that)
```

What counts as "a change"? Everything you do from pressing `i` to pressing `Esc` is one change. A command such as `dw` or `:s` is one change. A macro run counts as one change per command it performs, but a count (`3@a`) is separate commands. So one `u` usually undoes one thought. If you type a long paragraph in Insert mode and want finer steps, press `Ctrl-g u` inside Insert mode to start a new undo block at that point.

#### The tree

Here is what makes Neovim different. Imagine you start with the text `x`. You append `a` (state 1: `xa`). You undo (back to state 0: `x`). You append `b` (state 2: `xb`). In an ordinary editor, `xa` is lost, because redo is unavailable after a new edit. In Neovim, state 1 is still there, on a **branch** of the undo tree. The history looks like this:

```text
0: x
├── 1: xa     (an older branch)
└── 2: xb     (where you are now)
```

Every change gets a **sequence number**, and the tree keeps all of them. To reach the old branch you use time rather than structure:

```text
g-   go back to the previous TEXT STATE in time order
g+   go forward to the next text state in time order
```

From state 2, `g-` goes to state 1, even though that is on another branch. That is what the second lab task asks for: append `a`, undo, append `b`, press `g-`, and the text is `xa` again. You did not type `a` a second time, you travelled to it.

#### Going further

```text
:undolist        list the branch ends ("leaves") with their number and time
:undo 3          go to text state number 3 directly
:undo 0          go back to the original text
:earlier 10m     go back to the text as it was ten minutes ago  (s, m, h, d)
:earlier 1f      go back to the text as of the last file write  (f)
:later 10m       and forward again
```

`:earlier 1f` is a particularly useful command: "take me back to what I last saved". And `:earlier 20m` is the answer to "I broke it a while ago and I am not sure when". From Lua or Vimscript, `undotree()` returns the whole structure, including `seq_cur` (the current state) and `seq_last` (the newest). The lab prints both after the branching edit so you can see the numbers behind `g-`.

#### Keeping undo across sessions

By default the undo history is lost when you close a buffer. The option `undofile` saves it to a file (in Neovim's state directory) so that undo works even after you have quit and reopened the file. Many people turn it on. The number of changes kept is `undolevels`, which defaults to 1000. Together they make it practically impossible to lose work, as long as the file was in the editor when you changed it.

For a visual picture, a plugin such as `undotree` draws the branches in a side window. You do not need it at first, and you will already understand what it shows.

#### Putting the three ideas together

A confident way to work is: use `u` freely, as often as you like; let `Ctrl-o` and `g;` return you to where you were or where you edited; set marks only for places you will want in an hour; and trust `g-`, `:earlier` and `undofile` if something goes wrong. After a few weeks you will find that you edit with less fear and with fewer manual saves.

The lab makes each of these concrete. You set marks and compare `'a` with `` `a ``, retrace a jump path with `Ctrl-o`, press `g;` to visit your edits in reverse, and read back `undotree()` after a branching edit. The tasks check the final text, so the delete between a mark and the cursor, the restored branch and the return to the first edit have to be exactly right.
