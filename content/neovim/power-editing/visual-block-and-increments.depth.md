## What Visual mode keeps track of

When you leave Visual mode, Neovim stores the selection's start, end and shape, and exposes it as the marks `'<` and `'>` and as the target of `gv`. That is why `:'<,'>` works: the command line is not "seeing" the selection, it is using those two marks. It also explains a surprise: `'<` and `'>` always describe the *last* selection in the buffer, even if you made it ten minutes ago, so a `:'<,'>s/...` typed later, without a new selection, acts on the old one. The mode is also available programmatically as `vim.fn.mode()` (with values `v`, `V` and `\x16` for block) and through `vim.fn.getpos('v')` while it is active, which is what plugins use to read a selection.

A block selection also remembers whether it was extended with `$`. That flag is why `$A` appends at each line's end and a plain `A` does not. The register that results from yanking a block is of type blockwise with a width, and a later `p` pastes it as a rectangle. If you ever need to build one, `vim.fn.setreg('a', {'x', 'y'}, 'b')` does it.

## Why block insert copies on Esc

Block `I` and `A` are implemented in a particular way: you type the text on the first line, and when you leave Insert mode Neovim **replays** the typed text on the remaining lines. Two consequences follow. If the first line's typed text was edited in the middle (backspace, cursor movement, a completion), the replay may not reproduce what you saw, because it copies the final inserted text, not the keystrokes. And if you leave with `Ctrl-c`, the replay is skipped. When a block insert does not spread to the other lines, those are the two things to check.

## Number formats

`nrformats` is a comma-separated list that decides what counts as a number: `bin` (0b101), `hex` (0x1f), `octal` (007 treated as octal), `alpha` (a single letter is incremented as if it were a digit) and `unsigned` (ignore a leading minus sign). Neovim's default is `bin,hex`. With `octal`, `007` would become `010`, which is almost never what someone editing a zero-padded identifier wants, which is why it is off. Setting `nrformats+=alpha` makes `Ctrl-a` on a letter step through the alphabet (handy for numbering lists with letters), and `unsigned` stops `foo-5` from being read as the negative number `-5`, which matters for names like `item-5` and dates like `2024-05-01`. If `Ctrl-a` does something odd to a date, `unsigned` is the first thing to try.

## Decisions and trade-offs

**Block mode, `:normal` or a macro for a column edit.** Block mode is the most visual and best for a few lines when you can see them. `:%normal` is better for a known range and for very long ranges. A macro is better when each line also needs something else. In terms of repeatability, `:normal` and macros can be reused with a different range, while a block selection is a one-time thing, though `gv` and `.` help with the second case.

**`virtualedit=block`.** It lets the cursor go to columns where there is no text in block mode, so you can draw a rectangle across short lines and then insert, and the short lines get padded. If you edit tables and aligned text often, it is worth turning on. If you do not, it can confuse, because the cursor seems to wander into empty space.

**`g Ctrl-a` or generating numbers.** If the lines already have numbers, `g Ctrl-a` is shortest. If you need to create a list of numbers from nothing, `:put =range(1,N)` or a macro with `Ctrl-a` is more direct. If you need numbers *inside* existing text (for example turning `x`, `x`, `x` into `x1`, `x2`, `x3`), use a substitute with `\=` and `line('.')`, or the Visual `g Ctrl-a` on a block that holds the digits.

**Visual selection as part of a repeated edit.** Visual operations repeat with `.` only on the same *amount* of text, not the same selection (the dot command redoes the operation on a region of the same size starting at the cursor). That is useful, but it is different from repeating an operator and a text object, which adapts to the new place. If you plan to repeat an edit with `.`, prefer an operator with a text object.

## How it fails

The typical problems are all about the shape. A **block that is one column off** gives a column of text in the wrong place, so check the highlighted region before pressing `I` or `d`. A **block over lines of different lengths** without `$` misses the ends of long lines. A **`Ctrl-c` instead of `Esc`** leaves a block insert on the first line only. An **accidental `Ctrl-a`** on a number you did not mean to change (the key is close to others, and in a terminal multiplexer such as `screen` it is the prefix, in which case you must press it twice). **Version-like text**: `v1.9` becoming `v2.9`. **Dates and names**: with `unsigned` off, text such as `item-5` or `2024-05-01` can be read as containing negative numbers. And **tabs**: a block is measured in screen columns, so lines indented with a tab and lines indented with spaces do not line up as you see them. If the result looks wrong, `u` and check `:set list` to see tabs and trailing spaces.

## In production

In real work, block mode is used for prefixing and suffixing lines in code (comments, quotes, trailing commas), editing columns in tabular data (CSV with fixed columns, aligned assignments, markdown tables), changing values in lists of key-value pairs, and aligning things after pasting. `Ctrl-a` and its relatives handle ticket numbers, ports, indices, version bumps in a config file, and the renumbering of ordered lists. Visual mode with `:` is the habit for any substitute you want to confine to a region. When reviewing a diff or a log, select with `V`, `y`, and paste to a scratch buffer to work on a copy. In a team context, there is no trace left behind, so the editor choice does not matter to anyone else, but if you often edit tables, consider a formatter (such as a markdown formatter) in your tooling so the alignment is correct for everyone after you save.

## Interview angles

A typical challenge: "add a prefix to ten lines" or "number these lines". Show a choice: block mode `I` for a handful, `:%s/^/- /` or `:%normal I- ` for a range, and `g Ctrl-a` for sequences. If asked to explain the difference between `v`, `V` and `Ctrl-v`, one line each, and mention that `gv` and `'<,'>` make selection reusable. If asked about a time the editor surprised you, the `Ctrl-c`-versus-`Esc` block-insert story or the `v1.9` increment are good, honest examples. They show that you know the edge cases and how you debug them: check the mode, undo, retry with the right key.
