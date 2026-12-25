---
title: More than one coat pocket
level: beginner
minutes: 9
summary: "You copy a name, delete the old one, paste, and get the old one back. This happens to everybody in the first week. The reason: copying and deleting put things in the same pocket. But you've got 26 others, and one of them only ever contains what you've copied."
outcomes:
  - Explain why pasting sometimes brings the wrong thing
  - Use the yank register and the black hole
  - Exchange text with other programs
  - Paste in insert mode and on the command line
key_points:
  - Delete, change and copy all put text in the unnamed register.
  - "Register 0 only holds what you've copied. \"0p."
  - "\"_d deletes without keeping anything."
  - "\"+ is the system's clipboard."
  - "Ctrl-r pastes while typing."
references:
  - {kind: docs, title: "Copying and moving text", url: "https://neovim.io/doc/user/change/", source: Neovim, minutes: 15, why: "The section \"registers\" lists all ten kinds."}
  - {kind: docs, title: "Making small changes", url: "https://neovim.io/doc/user/usr_04/", source: Neovim, minutes: 12, why: "Copying and pasting calmly explained, with the clipboard at the end."}
  - {kind: docs, title: "Providers: clipboard", url: "https://neovim.io/doc/user/provider/", source: Neovim, minutes: 5, why: "If the clipboard doesn't work, for instance over SSH: which tool's missing."}
interview:
  - q: You yank a word and want to replace three others with it. After the first, the wrong thing's pasted. Why?
    level: beginner
    a: "Because replacing puts the deleted word in the unnamed register, and p takes from there. Solutions: \"0p, since register 0 only receives yanks. Or in visual mode P instead of p, that leaves the register alone. Or change with ciw, then Ctrl-r 0, that can even be repeated with the dot."
  - q: "How do you copy from Neovim to another program?"
    level: beginner
    a: "With the plus register, so the quotation mark, plus and then y with a motion. If I want it always, I set clipboard to unnamedplus. If it doesn't work, checkhealth tells me which tool is missing. Over SSH the terminal can pass it through with OSC 52, which Neovim supports itself since 0.10."
---
You copy a name with `yiw`. You go to the old name, delete it with `diw`, press `p`, and out comes … the old name.

Nothing's broken. `d` in Neovim is **cutting**, not deleting. Both `y` and `d` put the text in the same coat pocket, and `p` takes out what was last put in. Other editors don't notice the difference, since `Delete` there doesn't touch the clipboard at all.

:::slides
title: What's in which pocket?
frames:
  - title: "yiw on Asha"
    text: "Copying fills **two** pockets: the unnamed one and the pocket `0`."
    viz:
      - {type: map, title: registers, entries: [['""', Asha], ['"0', Asha]], tones: {'""': active, '"0': found}}
  - title: "diw on Ravi"
    text: "Deleting overwrites the unnamed one. **The 0 remains.**"
    viz:
      - {type: map, title: registers, entries: [['""', Ravi], ['"0', Asha]], tones: {'""': bad, '"0': found}}
  - title: 'p or "0p'
    text: "`p` takes from the unnamed one: Ravi. `\"0p` from the 0: Asha."
    viz:
      - {type: map, title: registers, entries: [['""', Ravi], ['"0', Asha]], tones: {'"0': active}}
:::

These pockets are called **registers**. You choose one with `"` and its name, **before** the command.

## Three that solve everyday life

:::compare
title: Three solutions for the same annoyance
tabs:
  - label: '"0p'
    text: |
      "Paste what I last **copied**, whatever I've deleted since then."

      Remember this one if you only remember one.
  - label: '"_d'
    text: |
      The **black hole**. Delete, and really away: `"_dd`. The other registers remain as they are.
  - label: "P in visual mode"
    text: |
      Select, then `P` (capital) instead of `p`: replaces the selection without its text overwriting your copy.
:::

And the most elegant, since it can be repeated with the dot: `ciw`, then **`Ctrl-r 0`**, `Esc`. The next place: `.`

:::quiz
questions:
  - q: "You copy a line (`yy`), delete four others with `dd`, and then want to paste the copied one. What do you type?"
    options: ["p", "u", "\"0p", "\"4p"]
    answer: 3
    why: "The four deletions are in `\"\"` and `\"1` to `\"4`, the copy is safe in `\"0`."
  - q: "After `yy`, `p` pastes a new line. After `yiw`, in the middle of the line. How does Neovim know?"
    options: ["By chance", "From the file type", "From the length", "The register remembers whether it's characters or whole lines"]
    answer: 4
    why: "That's why `yy` and `y$` behave differently when pasting, even if it's the same text."
:::

## Pockets of your own

`"ayy` puts the line in pocket `a`. `"ap` takes it out again. 26 of them, and they remain, even after quitting.

With a **capital letter** something's added: `"Ayy` appends. So you walk through a file and collect: `"ayy`, further down `"Ayy`, further `"Ayy`, and then `"ap` pastes everything at once.

:::cards
title: What else is in there
items:
  - {front: "`:reg`", back: "Shows all of them with their contents. If in doubt, look."}
  - {front: "`\"1` to `\"9`", back: "The last nine **deleted** lines. `\"1p`, and then `u.u.u.` goes through them one after another."}
  - {front: "`\"-`", back: "The last small deletion, less than a line."}
  - {front: "`\"/`, `\":`, `\"%`", back: "Last search, last command, name of the file."}
  - {front: "`\"=`", back: "A calculator. In insert mode `Ctrl-r =`, `24*60`, Enter: writes 1440."}
:::

A macro (`qa … q`) is stored in the same pockets, by the way. So `"ap` shows you a recorded macro as text, and `"ayy` can make a line into one. Don't use the same letter for both.

## Out into the world

What you copy in Neovim isn't in the clipboard of your system at first. The bridge is the register **`+`**:

:::sort
prompt: "Which command?"
buckets: ['"+y', '"+p', "Ctrl-r"]
items:
  - {text: "Copy a paragraph for an email", into: '"+y', why: '`"+yip`'}
  - {text: "Paste an error message from the browser", into: '"+p', why: "Also keeps the indentation as it was."}
  - {text: "Paste while typing, in insert mode", into: "Ctrl-r", why: "`Ctrl-r +`"}
  - {text: "Put the word you've just copied in a search", into: "Ctrl-r", why: "`/` and then `Ctrl-r 0`. Works on every command line."}
:::

If you'd like it always to be like that: `vim.o.clipboard = 'unnamedplus'`. Then `y` and `p` are the same as copy and paste in the system. The price: every `dw` also overwrites what you copied in the browser. Try out which bothers you less.

:::note
kind: tip
title: Over SSH
text: "On a server there's no clipboard. Current terminals can pass it through (OSC 52), Neovim recognises that by itself since 0.10. If it doesn't work, `:checkhealth` says what's missing."
:::

:::order
prompt: "Replace three names, without annoyance"
items:
  - "`yiw` on the right name"
  - "To the first wrong one"
  - "`ciw`, `Ctrl-r 0`, `Esc`"
  - "To the second: `.`"
  - "To the third: `.`"
why: "The dot repeats \"change the word to what's in register 0\". It still holds the copy, since only `y` writes there."
:::

:::video
youtube_id: bBU7gVNqVFw
title: "Registers Explained - Vim Tips & Tricks - Stop Losing Text in Vim"
channel: Marco Peluso
minutes: 6
why: "The most important registers, shown with everyday examples."
:::

:::think
prompt: |
  Many people map `d` to `"_d`, so that deleting never overwrites the clipboard. What do they gain, and what do they lose? Would you do it?
answer: |
  **Gained:** the annoyance from the beginning of the lesson is gone. Copy, delete, paste gives the copy. As in other editors.

  **Lost:** moving. `dd`, go down, `p` is one of the most frequent things of all, and works precisely **because** `d` keeps it. Also `xp` (swap two letters) and `ddp` (swap two lines). If `d` goes into the black hole, you need a second command for cutting.

  And then: on every other computer, on the server, with a colleague, `d` does what it's always done. The more you change the basic vocabulary, the more foreign the language is elsewhere. For additional keys that's no problem, but for `d` it is.

  I'd rather have an **extra** key: `<leader>d` for `"_d` and `<leader>p` for `"0p`. The basic language remains, and the special case has a short name.

  By the way: that you've got to think about it at all is a sign of something else. Whoever has the habit of `ciw` + `Ctrl-r 0` hardly ever gets into the situation. It's often better to learn a different movement than to change the tool.
:::
