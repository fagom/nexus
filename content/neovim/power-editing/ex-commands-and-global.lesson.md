---
title: Instructions to the whole class
level: intermediate
minutes: 10
summary: "\"Everybody with blue shoes, sit down.\" One sentence, and 14 children move. You didn't go to each one. That's :global: find all lines that match, and do something with them. The oldest part of Vim, and for large tidying up still the quickest."
outcomes:
  - Name lines with ranges
  - Move, copy, sort and filter lines
  - Use :global and :vglobal
  - Combine it with :normal
key_points:
  - "Range, command. :10,20d deletes lines 10 to 20."
  - ":g/pattern/command does it on every line that matches."
  - ":v does it on all the others."
  - ":%!command sends the text through a shell program."
  - Everything typed can be seen, repeated and passed on.
references:
  - {kind: docs, title: "Command-line mode", url: "https://neovim.io/doc/user/cmdline/", source: Neovim, minutes: 20, why: "Ranges in detail, and how to edit the line."}
  - {kind: docs, title: "Repeating, :global", url: "https://neovim.io/doc/user/repeat/", source: Neovim, minutes: 8, why: "The exact procedure: first mark, then carry out."}
  - {kind: docs, title: "Making big changes", url: "https://neovim.io/doc/user/usr_10/", source: Neovim, minutes: 15, why: "Ranges, :global and filters with examples."}
interview:
  - q: "What does :g!/error/d do?"
    level: intermediate
    a: "It deletes all lines that do not contain error, the same as :v/error/d. So only the lines with error remain, like a grep in the editor. For a log file I use that often, and u brings everything back."
  - q: Where does the name grep come from?
    level: beginner
    a: "From exactly this command: g/re/p, so global, regular expression, print. In the ed editor from the 1970s. Vim still has it."
---
A teacher in front of 40 children. They could go to each one with blue shoes and tell them to sit down. Or say:

> **"Everybody with blue shoes, sit down."**

So far you've gone to each place yourself. Now you'll learn to speak to the whole class.

## Where: the range

A command after the colon applies to **this line**. If you put a range in front, to that:

:::cards
title: Naming lines
items:
  - {front: "`:10,20d`", back: "Lines 10 to 20."}
  - {front: "`:.,$d`", back: "From here (`.`) to the end (`$`)."}
  - {front: "`:.,+3d`", back: "This one and three more."}
  - {front: "`:%d`", back: "All."}
  - {front: "`:'<,'>d`", back: "The selection. Appears by itself if you press `:` after selecting."}
  - {front: "`:/BEGIN/,/END/d`", back: "From the next line with BEGIN to the one with END."}
:::

## What: line commands

:::compare
title: Useful verbs
tabs:
  - label: "d, m, t"
    text: |
      `:5d` delete. `:5m 20` **m**ove line 5 behind line 20. `:5t.` copy line 5 here (**t**o), without going there.

      `:5t.` is worth gold: "the same as in line 5, here."
  - label: sort
    text: |
      `:%sort` sort. `:%sort n` by numbers. `:%sort u` and without duplicates.
  - label: "!"
    text: |
      Send lines through **any program** and put back the result:

      `:%!jq .` tidies up JSON.

      `:'<,'>!column -t` makes a neat table.
  - label: norm
    text: |
      `:%norm A;` types the keys `A;` on every line.
:::

## Who: :global

:::slides
title: ":g/debug/d"
frames:
  - title: "First step: look"
    text: "Goes through all the lines and **marks** the matching ones."
    viz:
      - {type: lines, values: ["total = 0", "debug(total)", "for item in cart:", "debug(item)", "total += item"], tones: {1: amber, 3: amber}}
  - title: "Second step: do"
    text: "On each of the marked ones, the command: `d`."
    viz:
      - {type: lines, values: ["total = 0", "debug(total)", "for item in cart:", "debug(item)", "total += item"], tones: {1: bad, 3: bad}}
  - title: "Result"
    text: "One `u` brings both back."
    viz:
      - {type: lines, values: ["total = 0", "for item in cart:", "total += item"]}
:::

The form's always `:g/pattern/command`. `:v` is the opposite: all lines which **don't** match.

:::order
prompt: "From the simple to the surprising"
items:
  - "`:g/TODO/p`: show all the lines with TODO"
  - "`:v/error/d`: keep only the lines with error (log file!)"
  - "`:g/^$/d`: away with empty lines"
  - "`:g/^def /t$`: copy all function headers to the end, a table of contents"
  - "`:g/^/m0`: turn the file upside down"
why: "The last: take each line and move it to the top. At the end, the last one's at the top. No loop in sight."
:::

Read the third one aloud: "on every line with nothing between beginning and end: delete." If a `:g` command frightens you, that's the way in. First the condition, then the verb. And test the condition alone with `p` before you put a `d` behind it.

(The first, by the way, is where `grep` got its name: **g**/**re**/**p**, *global, regular expression, print*.)

:::quiz
questions:
  - q: "How do you put a semicolon at the end of every line that contains `return`?"
    options: [":%s/return/;/", ":g/return/norm A;", ":g/return/;", "With a macro only"]
    answer: 2
    why: "`:g` chooses the lines, `:norm` types on them."
  - q: "`:g/x/s/x/y/g`: is that the same as `:%s/x/y/g`?"
    options: ["Yes. :g is only worth it if the condition is different from what's being replaced, e.g. :g/price/s/20/25/", "No, completely different", "Only in small files", "The first is quicker"]
    answer: 1
    why: "\"In lines with *price*, replace 20 by 25.\" That's what the combination is good for."
:::

## Think in sentences

:::sort
prompt: "Which one fits?"
buckets: [":s", ":g", "filter with !"]
items:
  - {text: "Replace `http:` by `https:` everywhere", into: ":s", why: "Text for text."}
  - {text: "Delete all comment lines", into: ":g", why: "`:g/^\\s*#/d`"}
  - {text: "Sort a CSV by the third column", into: "filter with !", why: "`:%!sort -t, -k3`. (Or `:sort` with a pattern.)"}
  - {text: "Increase the number in all lines with `version`", into: ":g", why: "`:g/version/exe \"norm \\<C-a>\"`"}
:::

:::note
kind: tip
title: The command line is a text too
text: "`q:` opens your earlier commands in a window, in which you can edit with all the normal keys. Enter carries out the line. `@:` repeats the last command. And with the arrow up after a few letters, only the matching ones come."
:::

:::note
kind: warning
title: With large files
text: "`:g/pattern/d` puts every deleted line in the register, one after the other, and that gets slow with a million lines. `:g/pattern/d _` throws them into the black hole and is much quicker."
:::

:::video
youtube_id: KmDYy6mcXvY
title: "Mastering Vim: Vim Substitute Command Explained, Search and Replace Like a Pro"
channel: programming404 (iceman404)
minutes: 7
why: "Ranges and patterns in practice, the basis for :global."
:::

:::think
prompt: |
  You have a log file with 200,000 lines. You need: only the lines with `ERROR`, without those from the health check (`/health`), only the time and the message, and each message only once. How do you do it in Neovim, and when would you do it in the shell instead?
answer: |
  In Neovim, in four sentences:

  ```text
  :v/ERROR/d _
  :g/\/health/d _
  :%s/\v^(\S+ \S+) .{-}ERROR /\1 /
  :%!awk '{k=$0; sub(/^[^ ]+ [^ ]+ /, "", k)} \!seen[k]++'
  ```

  The last sends everything through `awk`: put the time aside, and only let a message through the first time it comes. (The backslash before `!` is necessary, otherwise Neovim puts your previous shell command there.)

  The advantage: **after every step you look at it**. "Oh, there's `Error` in small letters too." `u`, change, again. You're exploring.

  In the shell it'd be a line such as `grep ERROR app.log | grep -v /health | …`. That's better if

  - it'll be needed again (put it in a script),
  - the file's too large to open (from some GB on),
  - it's on a server and you only need the result.

  Practical is a mixture: explore in the editor until you know what you want, and then write it down as a shell line. Or from the editor directly: `:%!grep ERROR` does the same as the first line.

  It's no coincidence that they look so similar: `grep`, `sed` and Vim all come from the same editor, `ed`. You've learned one language here and got three tools.
:::
