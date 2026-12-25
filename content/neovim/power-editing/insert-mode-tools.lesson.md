---
title: Small helpers while typing
level: intermediate
minutes: 9
summary: "Insert mode is meant to be short. But while you're in it, you needn't be helpless: complete long names with two keys, delete a word without the arrow keys, quickly do a command, and turn four letters into your whole address."
outcomes:
  - Complete words, lines and file names without a plugin
  - Correct without leaving insert mode
  - Carry out a single normal command
  - Set up abbreviations
key_points:
  - "Ctrl-n completes from the words that are already there."
  - "Ctrl-x opens special completions, f for files, l for lines, o for the language server."
  - "Ctrl-w deletes a word, Ctrl-u to the beginning of the line."
  - "Ctrl-o allows one normal command."
  - A short insert is a good unit for undo and dot.
references:
  - {kind: docs, title: "Insert mode", url: "https://neovim.io/doc/user/insert/", source: Neovim, minutes: 20, why: "All keys, and all kinds of completion."}
  - {kind: docs, title: "Abbreviations", url: "https://neovim.io/doc/user/map/", source: Neovim, minutes: 8, why: "When exactly they expand, and how to prevent it."}
  - {kind: docs, title: "Changes in 0.12", url: "https://neovim.io/doc/user/news-0.12/", source: Neovim, minutes: 15, why: "The option autocomplete, which shows suggestions while typing without a plugin."}
interview:
  - q: How do you complete without any plugins?
    level: intermediate
    a: "Ctrl-n suggests words from the open buffers. Ctrl-x Ctrl-f file paths, Ctrl-x Ctrl-l whole lines, Ctrl-x Ctrl-o asks the language server. From 0.12 on, the option autocomplete shows it while typing. For many people that's enough, a plugin mostly brings more sources and nicer presentation."
  - q: "Why should you keep inserts short in Vim?"
    level: beginner
    a: "Because everything between entering and leaving insert mode is one change. u takes back exactly this, and the dot repeats exactly this. If I type for ten minutes without Esc, one u removes ten minutes of work, and nothing useful can be repeated. So I press Esc at every pause for thought, or set a break with Ctrl-g u."
---
A cook at the chopping board doesn't go to the cupboard for every pinch of salt. What's needed often stands **within reach**.

Insert mode should be short: in, type, out. But a few things are within reach there, so that you don't have to leave for every trifle.

## Finish typing for me

Type two or three letters and press **`Ctrl-n`**. Neovim looks in all open files for words that begin like that.

:::slides
title: Completing without a plugin
frames:
  - title: "cal, then Ctrl-n"
    text: "A list appears. The first is already entered."
    viz:
      - {type: lines, title: suggestions, values: [calculate_total, calendar, callback], tones: {0: active}}
  - title: "Ctrl-n again"
    text: "The next. `Ctrl-p` back."
    viz:
      - {type: lines, title: suggestions, values: [calculate_total, calendar, callback], tones: {1: active}}
  - title: "Go on typing"
    text: "Accepted. `Ctrl-e` instead takes it back, so what you'd typed yourself remains."
    viz:
      - {type: lines, title: suggestions, values: [calendar], tones: {0: found}}
:::

This doesn't know a programming language. It only knows words, which is enough astonishingly often: the name you need is nearly always already somewhere.

For special things, `Ctrl-x` first:

:::cards
title: "Ctrl-x, and then"
items:
  - {front: "`Ctrl-f`", back: "**F**ile names. `./sr` becomes `./src/`."}
  - {front: "`Ctrl-l`", back: "Whole **l**ines. For repetitive code."}
  - {front: "`Ctrl-o`", back: "Asks the language server (**o**mni). Knows types and methods."}
  - {front: "`Ctrl-k`", back: "From a dictionary, if you've set one."}
  - {front: "`s`", back: "**S**pelling suggestions (with `:set spell`)."}
:::

From **0.12** on there's `vim.o.autocomplete = true`: then the list comes by itself while you type.

## Typing errors

:::compare
title: Correct without leaving
tabs:
  - label: "Ctrl-w"
    text: |
      Deletes the **word** before the cursor. Usually quicker than going back letter by letter.
  - label: "Ctrl-u"
    text: |
      Deletes everything up to the beginning of what you've typed.
  - label: "Ctrl-t / Ctrl-d"
    text: |
      Indent the line further, less.
  - label: "Ctrl-r"
    text: |
      Paste from a register: `Ctrl-r 0`, `Ctrl-r +`.
:::

`Ctrl-w` and `Ctrl-u` also work in the terminal, by the way. Learn once, use everywhere.

## Quickly one command

**`Ctrl-o`**: one normal command, then you're back in insert mode.

`Ctrl-o zz` puts the line in the middle of the screen. `Ctrl-o D` deletes the rest. `Ctrl-o 0` to the beginning.

:::quiz
questions:
  - q: "You type a long paragraph for ten minutes without leaving insert mode. Then `u`. What happens?"
    options: ["The last word goes", "Nothing", "The whole ten minutes go: an insert is one step", "The last line goes"]
    answer: 3
    why: "`Ctrl-r` brings it back. That's why: `Esc` at every pause for thought. Or `Ctrl-g u`, that makes a cut without leaving."
  - q: "How often's too often for `Ctrl-o`?"
    options: ["Never", "Always", "Once a day", "If you do three in a row, Esc would've been simpler"]
    answer: 4
    why: "It's for the single exception."
:::

## Abbreviations

```lua
vim.keymap.set('ia', 'addr', '12 Lake Road, Pune 411001')
vim.keymap.set('ia', 'teh', 'the')
```

Type `addr` and a space: the entire address is there. `teh` corrects itself for ever.

(`'ia'` as a mode has been available since 0.10. In older instructions you'll see `:iabbrev addr …`.)

It only expands if it's a **whole word**, so `address` remains `address`.

:::sort
prompt: "Abbreviation, snippet or completion?"
buckets: [Abbreviation, Snippet, Completion]
items:
  - {text: "Your constantly recurring typing error", into: Abbreviation, why: "Without thinking, without a key."}
  - {text: "The framework of a test function with places to fill in", into: Snippet, why: "`vim.snippet` is built in, the language server or a plugin supplies the templates. `Tab` jumps to the next gap."}
  - {text: "A long function name you've already used", into: Completion, why: "`Ctrl-n`."}
  - {text: "Your email signature", into: Abbreviation, why: "`sig` and a space."}
:::

Special characters: `Ctrl-k` and two letters. `Ctrl-k E u` gives €, `Ctrl-k - >` gives →. For ₹ `Ctrl-v u20b9` (the number of the character).

:::order
prompt: "A good insert"
items:
  - "Get in at the right place: `A`, `o`, `ciw`"
  - "Type, finish long names with `Ctrl-n`"
  - "Mistake? `Ctrl-w`, on"
  - "`Esc` as soon as the thought is finished"
why: "So `u` undoes a thought, and `.` repeats a thought."
:::

:::note
kind: tip
title: Where's your Esc key?
text: "It's far away. Many people put it on Caps Lock (setting of the operating system) or type `jk`: `vim.keymap.set('i', 'jk', '<Esc>')`. `Ctrl-[` always works, everywhere, and is the same as Esc."
:::

:::video
youtube_id: tnlgQFQi2s4
title: "Neovim 0.12 Native Autocomplete Is Almost Good Enough"
channel: Sam Natale
minutes: 9
why: "How far you get without a completion plugin, and what's still missing."
:::

:::think
prompt: |
  In your editor, an AI suggests entire blocks while you type, plus the language server its methods, plus words from the buffer. You notice that you type less but constantly read and reject. What would you change?
answer: |
  Three sources that all speak **at the same time** are like three colleagues who all interrupt you at every word. Each of them's helpful. Together you no longer get a thought to the end.

  First ask what each is good for:

  - **Words from the buffer / language server:** you know what you want and are sparing yourself the typing. Has to be instant, and right. A list with five entries that you overlook if you go on typing.
  - **AI suggestion:** you perhaps **don't yet** know what you want. Then you have to read, and reading somebody else's code costs more than typing your own two lines.

  What I'd try:

  1. The AI suggestion **on request**, with a key instead of by itself. Then you ask when you have a question.
  2. The list only from two or three letters on, and with a short delay.
  3. For larger things, not in the line at all: describe the task to an agent, look at the result as a **diff**. That's a different activity with a different rhythm.

  Then watch a simple number for a week: how often do you accept a suggestion and then change it? If it's more than half, it's costing you more than it brings.

  And one hour a day with everything off. Not out of nostalgia, but to notice what you're thinking yourself.
:::
