---
title: Cutting columns out of the page
level: intermediate
minutes: 9
summary: "Scissors usually cut along the line. But sometimes you need the third column of a table, from top to bottom. Ctrl-v gives you scissors for rectangles, and with two more keys, twelve zeros become the numbers 1 to 12."
outcomes:
  - Choose between characters, lines and blocks
  - Insert something in many lines at once
  - Renumber lists
  - Know when an operator without a selection is better
key_points:
  - "v characters, V lines, Ctrl-v block."
  - "In the block, I inserts in front, A behind, for all lines."
  - "$A appends at the end, even with different lengths."
  - "g Ctrl-a makes a sequence out of equal numbers."
  - If a text object exists, you don't need to select.
references:
  - {kind: docs, title: "Visual mode", url: "https://neovim.io/doc/user/visual/", source: Neovim, minutes: 15, why: "With drawings for all block commands."}
  - {kind: docs, title: "Making small changes", url: "https://neovim.io/doc/user/usr_04/", source: Neovim, minutes: 10, why: "The section \"Visual mode\" for getting started."}
  - {kind: docs, title: "Changing numbers", url: "https://neovim.io/doc/user/change/", source: Neovim, minutes: 6, why: "Ctrl-a and its relatives, also for hexadecimal and dates by plugin."}
interview:
  - q: When do you select, and when do you use an operator directly?
    level: intermediate
    a: "If there's a noun for it, directly, so ci( or dap. It's shorter, and the dot repeats it properly. I select when the area doesn't have a name, when I want to see it before I act, or for rectangles over several lines."
  - q: "How do you number a list of 20 lines without typing the numbers?"
    level: intermediate
    a: "I put the same number, 0, in front of every line, for example with a visual block and a capital I. Then I select all the lines and press g Ctrl-a. The first is raised by 1, the second by 2 and so on. Without the g, every line would be raised by the same amount."
---
So far: verb, then noun. `diw`. Neovim does it at once.

**Visual mode** turns that round: first show, then act. Like in the shop: "This one … and this one … and that. Wrap them up, please."

:::compare
title: Three kinds of scissors
tabs:
  - label: "v"
    text: |
      **Characters.** From here to there, across lines too.
  - label: "V"
    text: |
      **Lines.** Whole ones. `Vjj` = three lines. The most common.
  - label: "Ctrl-v"
    text: |
      **A rectangle.** Columns 5 to 9 in lines 3 to 20. No ordinary editor for text can do that.
:::

Every motion extends the selection, and text objects work too: `vip` selects the paragraph. `o` jumps to the other end (if you began in the wrong place). `gv` brings back the last selection.

Then a verb: `d`, `c`, `y`, `>`, `U` (capitals), `:` (a command for these lines).

## Typing in many lines at once

:::slides
title: "Ctrl-v jj I, then -, Space, Esc"
frames:
  - title: "Ctrl-v, jj"
    text: "A narrow rectangle: column 1, three lines."
    viz:
      - {type: grid, cells: [[t,e,a," "],[r,i,c,e],[s,a,l,t]], tones: {"0,0": active, "1,0": active, "2,0": active}}
  - title: "I (capital), type"
    text: "While typing, you only see it **in the first line**. Don't be alarmed."
    viz:
      - {type: grid, cells: [["-"," ",t,e,a," "],[r,i,c,e," "," "],[s,a,l,t," "," "]], tones: {"0,0": amber, "0,1": amber}}
  - title: "Esc"
    text: "Now it appears in all."
    viz:
      - {type: grid, cells: [["-"," ",t,e,a," "],["-"," ",r,i,c,e],["-"," ",s,a,l,t]], tones: {"0,0": found, "0,1": found, "1,0": found, "1,1": found, "2,0": found, "2,1": found}}
:::

:::cards
title: In the block
items:
  - {front: "`I`", back: "Insert in front of the rectangle."}
  - {front: "`A`", back: "Append behind it."}
  - {front: "`$A`", back: "Append at the **end of each line**, however long it is."}
  - {front: "`c`", back: "Replace the rectangle."}
  - {front: "`r-`", back: "Fill the rectangle with `-`."}
  - {front: "`d`, then `P`", back: "Cut out a column, paste it somewhere else."}
:::

:::quiz
questions:
  - q: "You've selected with `V` (lines) and press `I`. It doesn't insert in all the lines. Why?"
    options: ["A bug", "Inserting in all lines is only possible in the block. Ctrl-v switches the selection to it", "You need a plugin", "The file's read-only"]
    answer: 2
    why: "You can change between the three kinds at any time, the selection stays."
  - q: "Lines of different lengths should all get a `;` at the end. How?"
    options: ["Ctrl-v, jjj, $, A;, Esc", "Ctrl-v, select, A;", "Only with a macro", "V, ;"]
    answer: 1
    why: "The `$` makes the right edge ragged: each line up to its end. Or `:'<,'>norm A;`."
:::

## Counting

`Ctrl-a` increases the number under or after the cursor by 1. `Ctrl-x` decreases. `10<Ctrl-a>` by 10. You don't even have to be on it.

And then the magic trick. You need a list 1 to 5:

:::slides
title: "yyp… then g Ctrl-a"
frames:
  - title: "Copy a line"
    text: "`yy4p`"
    viz:
      - {type: lines, values: ["0. item", "0. item", "0. item", "0. item", "0. item"]}
  - title: "Select all: Vip or V4j"
    text: "Whole lines, five of them."
    viz:
      - {type: lines, values: ["0. item", "0. item", "0. item", "0. item", "0. item"], tones: {0: active, 1: active, 2: active, 3: active, 4: active}}
  - title: "g Ctrl-a"
    text: "The first by 1, the second by 2, the third by 3 …"
    viz:
      - {type: lines, values: ["1. item", "2. item", "3. item", "4. item", "5. item"], tones: {0: found, 1: found, 2: found, 3: found, 4: found}}
:::

Without the `g` all of them would become 1.

With a number in front, the steps get larger: `10g Ctrl-a` makes 10, 20, 30. That's how you number things so that something still fits in between later.

:::sort
prompt: "Which one?"
buckets: ["Ctrl-v", V, no selection]
items:
  - {text: "Move a whole function up", into: V, why: "`Vap`, `d`, … or simply `dap`."}
  - {text: "Delete the column with the prices from a table", into: "Ctrl-v", why: "A rectangle."}
  - {text: "Change the text in brackets", into: no selection, why: "`ci(`. It has a name."}
  - {text: "Put `//` in front of 10 lines", into: "Ctrl-v", why: "Or `gc9j`: commenting is built in."}
:::

## Both together

:::order
prompt: "Turn five words into a list in code"
items:
  - "`Ctrl-v`, `4j`: select the first column"
  - "`I`, `\"`, `Esc`"
  - "`gv`: the same selection again"
  - "`$A`, `\",`, `Esc`"
why: "`gv` saves selecting again. Two blocks, and `tea` has become `\"tea\",`."
:::

:::note
kind: insight
title: Block or multiple cursors?
text: "The block is a rectangle: the same column, lines one below the other. For places that are scattered about, there are multiple cursors, built in from 0.13 (`Q` sets one). The block remains quicker for tables, and is there on every server."
:::

:::video
youtube_id: BbQME5TXOKQ
title: "Learn Vim Grammar: Delete, Change, Yank & Text Objects"
channel: Codegiz
minutes: 10
why: "The language behind it: when a selection is worth it and when an operator is enough."
:::

:::think
prompt: |
  Somebody watches you and says: "I always do `viw` and then `c` instead of `ciw`. I can see what I'm hitting. Is that wrong?" What do you answer?
answer: |
  It isn't wrong. One key more, and in exchange, security. In the first weeks I'd even recommend it: you **see** what `iw`, `i(` and `ap` mean, and learn the nouns much faster that way.

  Sooner or later, two things speak for going without:

  1. **The dot.** `ciw` + `.` means "change the word here". `viw` + `c` + `.` means "change as many characters as the selection had just now". At a longer word, the rest remains. (Neovim 0.13 has changed exactly this, there the repetition works by meaning. But on every server with an older version it doesn't.)
  2. **The interruption.** Selecting is a question to yourself: "Is this right?" With words and brackets you don't need it any more at some point, since the answer's always yes.

  Where I'd always select: with everything that hasn't got a name. "From here to about there." And before something large: `vap`, look, "yes, exactly this function", `d`.

  So: use selecting as training wheels for nouns and as a tool for the nameless. If you notice that you've pressed `viw` and `c` without looking at the selection, you're ready to leave the `v` off.
:::
