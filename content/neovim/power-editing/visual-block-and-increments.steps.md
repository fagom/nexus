## 1
### Characters, lines, blocks

In the operators lesson you learned the order "verb, then noun": `d` and then `iw`. **Visual mode** turns that around. You choose the text first, and *then* say what to do to it. There are two situations where that is the better order: when the thing you want to change is awkward to name, and when you want to see exactly what you are about to change before you commit.

You enter Visual mode from Normal mode with one of three keys, and the key decides the **shape** of the selection:

```text
v         characterwise: from the start point to the cursor, as in a mouse selection
V         linewise: whole lines, however far along each line the cursor is
Ctrl-v    blockwise: a rectangle of columns, across lines
```

Once you are in, any motion extends the selection: `w`, `}`, `f)`, `G`, `/foo<CR>`, a count, anything you learned in the motions lesson. The highlighted region follows the cursor, and the bottom of the screen says `-- VISUAL --`, `-- VISUAL LINE --` or `-- VISUAL BLOCK --`. Then you type an operator: `d` deletes it, `c` changes it, `y` yanks it, `>` indents it, `U` upper-cases it, `J` joins the lines, `r{char}` replaces every character with that one. The selection is the "noun", and the operator you type next is the "verb". `Esc` leaves Visual mode without doing anything.

You can switch shape without starting again: while selecting with `v`, press `V` to widen to whole lines or `Ctrl-v` for a block. Pressing the key for the shape you are already in leaves Visual mode.

#### Text objects extend a selection

Text objects work in Visual mode, and they *grow* the selection each time you repeat them. Put the cursor in a word and type `viw`: the word is selected. Type `aw` and the selection takes in the following space. Inside a nested bracket expression, `vi(` selects the contents of the innermost pair, and pressing `i(` again selects the next pair out. `vip` selects a paragraph, and `ap` repeated takes in the following paragraphs too. This "expand until it covers what I mean" workflow is the reason many people like Visual mode: you do not have to know in advance how big the target is.

#### Moving around inside a selection

Two keys are essential when the start of the selection is wrong:

```text
o     move the cursor to the OTHER end of the selection, so you can adjust that end
O     in block mode, move to the other corner on the same line (horizontally)
gv    select the previous Visual area again
```

`o` is easy to forget and extremely useful: you stretch the selection too far to the right, press `o`, and now moving the cursor changes the left edge. `gv` is the safety net. You pressed `Esc` too soon, or ran a command and want to run another on the same lines: `gv` brings the selection back. In the lab, the block cell leaves Visual mode and then reselects.

#### A few operators worth knowing here

```text
~  u  U     toggle, lower, upper case
J  gJ       join the lines (with or without a space)
>  <        indent, unindent  (a count repeats:  3>)
=           re-indent using the language's rules
gq          reformat the text to 'textwidth'
:           start a command with the selection as the range  (:'<,'>)
```

In particular, `:` in Visual mode gives you `:'<,'>`, which turns any Ex command into one that acts on exactly the lines you can see highlighted. `Vjj:` then `sort` Enter sorts three lines. `Vip:s/foo/bar/g` replaces within a paragraph. This is the usual way to restrict a substitute.

#### Visual versus operators

Neither is better. A few guidelines. Use an operator and text object (`ciw`, `dap`) when you know the target and want `.` to repeat it. Use Visual when the target is irregular, you want to see it, or you want to apply an Ex command to it. And use **block** mode for anything that is really a column of text, which is the next step.

## 2
### I, A, c, r and $

Block mode (`Ctrl-v`) treats the text as a grid and selects a **rectangle** of it. That makes it the tool for any edit that applies to the same columns on many lines: adding a prefix, deleting a column, aligning, changing a value that appears in the same place on every row. Selecting is the same as in other Visual modes: press `Ctrl-v`, then move with `j`, `k`, `l`, `h`, `w`, `$`, or any motion, and the rectangle stretches between where you started and the cursor.

#### Insert and append on every line

```text
I{text}<Esc>    insert the text at the left edge of the block, on every line
A{text}<Esc>    append the text after the right edge of the block, on every line
```

You type the text once, on the first line. When you press `Esc`, Neovim copies it to every other line in the block. That is the whole trick. For example, to comment out three lines, put the cursor on the first, press `Ctrl-v`, `jj` to extend over three lines, and `I# <Esc>`. Each line gets `# ` before its first column. Press `Ctrl-c` instead of `Esc` and only the first line is changed, because the copy happens when you leave Insert mode in the usual way. That surprises everyone once.

A subtlety with `I`: lines that are *shorter* than the block's left edge are skipped, because there is no column there to insert before. With `A` the opposite holds: short lines are padded with spaces so that the text lines up after the block's right edge. In the lab you run `Ctrl-v jj A!` on three lines of different lengths and see exactly that.

#### Ragged lines: `$`

Which brings up the common job: add something to the **end of every line**, when the lines are not the same length. A plain block has straight edges, so `A` would put the text in a column, not at each line's end. The fix is the `$` key *inside* the selection: after you select the lines, press `$` and the block's right edge becomes "the end of each line", however long. Then `A` appends there.

```text
Ctrl-v  jj  $  A  ;  Esc      append a semicolon to the end of three lines
```

That is the first lab task, and it is the one block command people use most. Compare it with `:%normal A;`, which does the same for a range. Block mode shows you the lines as you select them, which is a good reason to prefer it for a handful of lines.

#### Change, replace, delete

```text
c{text}<Esc>   replace the block with the text, on every line
C              change from the left edge of the block to the end of each line
r{char}        replace every character in the block with {char}
d  x           delete the block
~  u  U        change the case of everything in the block
>  <           shift the text, starting at the block's left edge
```

`d` on a block removes the columns and closes the gap. That is the second task: select three lines, extend the block to cover `name: ` (the cursor at column one, and `5l` moves five more columns, six in all), and press `d`. The prefix disappears from every line, and the fourth line, outside the block, is untouched. `r-` is the fast way to draw a rule, for example to turn a heading's underline into dashes.

#### Yank and put a block

`y` yanks a block and keeps its shape (the register is blockwise). When you paste it with `p`, it goes in as a rectangle again, pushing the text on each line to the right, which is useful for reordering columns. This is the one place where charwise and blockwise registers behave very differently, and `:reg` shows the type.

#### Other useful corners

`O` (capital) moves the cursor to the other corner **on the same line**, so you can adjust the left or right edge in a block. And `gv` reselects the last block, so you can run a second command on the same rectangle. If a block seems to be the wrong size, check whether `virtualedit` is set to `block` in your configuration: with it, a block can extend past the end of short lines, which is sometimes exactly what you want.

## 3
### Ctrl-a and g Ctrl-a

Editing numbers is a surprisingly common task: bump a version, renumber a list, step through test cases. Neovim has two small commands for it.

```text
Ctrl-a    add 1 to the number at or after the cursor
Ctrl-x    subtract 1
5 Ctrl-a  add 5
```

Both look for a number on the current line, starting at the cursor, and change the first one they find. On `item 9`, `Ctrl-a` makes `item 10`, and `5 Ctrl-x` after that makes it `item 5`. A few details are worth knowing. The number may be anywhere to the right of the cursor, so you rarely need to position precisely. Negative numbers work: `-5` becomes `-4`. Leading zeros are kept: `007` becomes `008`. Hexadecimal numbers like `0x0f` become `0x10`. The behaviour depends on the option `nrformats`, which in Neovim defaults to `bin,hex` and does not include octal (so `007` is read as decimal) or `alpha` (which would let `a` become `b`).

There is a classic trap, shown in the lab: on a line like `v1.9`, `Ctrl-a` finds the *first* number, `1`, and gives `v2.9`, not `v1.10`. Put the cursor on the number you mean, or use a count and a motion first.

Like any change, the command can be repeated with `.`, and a count applies to the amount. `Ctrl-a` is therefore excellent in macros: record a macro that copies a line, bumps its number and moves on.

#### Visual mode: all the lines at once

In Visual mode, `Ctrl-a` adds one to the first number **in each selected line**. `VG` then `Ctrl-a` adds one to every line of a file. And there is the real prize:

```text
g Ctrl-a    add 1 to the first line, 2 to the second, 3 to the third ...
g Ctrl-x    subtract in the same increasing way
5 g Ctrl-a  steps of 5: add 5, then 10, then 15 ...
```

That is how you number a column. Make four lines that each contain `0`, select them with `VG`, press `g Ctrl-a`, and you get `1`, `2`, `3`, `4`. The harder lab task is exactly this, in four keys. With a count, `VG5g Ctrl-a` on lines that start at `1` gives `6`, `11`, `16`. Compare that with an ordinary `Ctrl-a` in Visual mode, which adds the same amount to every line and so changes nothing about their differences.

You can also select just a **column** of numbers with block mode and increment those, which is how you renumber a list in the middle of a line without touching other digits.

#### Generating numbers another way

For lists that do not start from existing numbers, there are two helpful tools. `:put =range(1,10)` inserts the numbers 1 to 10 on separate lines, using the expression register. And a substitute with `\=` can compute a replacement for each line: `:%s/^/\=printf('%02d ', line('.'))/` prefixes every line with a zero-padded line number. They are not needed every day, but they are the right answer when someone asks how to number lines.

#### Putting it together

Visual mode gives you the safest way to do an edit you are unsure about: you see the target before you change it. Block mode gives you column editing, which is difficult in many editors, with the single trick of the `$` key for ragged lines. And the number commands let you adjust values without retyping them. In the lab you use each: you select a block and watch the editor report its mode, edit ragged lines with and without `$`, change and replace in a rectangle, and then increment numbers, one at a time and as a sequence. The tasks check the exact result of your keystrokes, including that nothing outside the selection changed and that you stayed within the key budget.
