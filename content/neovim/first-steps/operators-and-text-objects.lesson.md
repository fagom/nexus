---
title: Verb, then noun
level: beginner
minutes: 10
summary: "\"Delete word.\" \"Change quotation, inside.\" You already speak this language. You only need the abbreviations: d, w, c, i and the quotation mark. That's the actual heart of Vim. Everything else in this course builds on it."
outcomes:
  - Combine operators and motions
  - Use text objects from any place inside
  - Repeat a change with the dot
  - Work out sentences you've never typed
key_points:
  - Operator plus motion, d for delete, c for change, y for copy.
  - "Text objects name a thing, i is inside, a is around."
  - The cursor may stand anywhere within the object.
  - "Doubled means the whole line: dd, cc, yy."
  - The dot repeats the last change. Think in repeatable changes.
references:
  - {kind: docs, title: "Making small changes", url: "https://neovim.io/doc/user/usr_04/", source: Neovim, minutes: 15, why: "Operators, dot, visual mode and text objects, step by step."}
  - {kind: docs, title: "Motion and operators", url: "https://neovim.io/doc/user/motion/", source: Neovim, minutes: 20, why: "The full list of operators and text objects."}
  - {kind: article, title: "Learn Vim For the Last Time", url: "https://danielmiessler.com/blog/vim", source: Daniel Miessler, minutes: 25, why: "Has made the picture \"verb, modifier, noun\" well known."}
interview:
  - q: "What's the difference between ciw and cw?"
    level: beginner
    a: "cw changes from the cursor to the end of the word, so if I'm in the middle, the beginning remains. ciw changes the entire word, wherever in it I'm standing. For repeating with the dot, ciw is therefore nearly always better, I don't have to hit an exact position."
  - q: Why is the dot command so important?
    level: intermediate
    a: "It repeats the last change completely, including typed text. If I formulate a change as one operator plus one text object, it's repeatable: search, ciw, type the new word, Esc, then n and dot for every other place. That's like search and replace, except that I decide each time."
---
You already speak this language:

- "**Delete** a **word**."
- "**Change** what's **inside the quotes**."
- "**Copy** the **paragraph**."

A verb, then a noun. Neovim only wants the abbreviations.

## Four verbs

:::cards
title: Four verbs are enough at first
items:
  - {front: "`d`", back: "**d**elete. (It also goes into the clipboard, so it's really cutting.)"}
  - {front: "`c`", back: "**c**hange: delete, and straight into insert mode."}
  - {front: "`y`", back: "**y**ank: copy. `p` pastes."}
  - {front: "`>` and `<`", back: "Indent, back again."}
:::

You know the nouns already: all the motions. `dw`: up to the next word. `d$`: to the end of the line. `dt)`: up to the bracket. `y}`: copy to the end of the paragraph. You've never learned `dG` by heart, but you know what it does.

:::slides
title: "d2w, letter by letter"
frames:
  - title: "Before"
    text: "Cursor on the `v` of `very`."
    viz:
      - {type: array, index: false, values: [a, very, very, good, day], tones: {1: active}}
  - title: "d"
    text: "Nothing happens. Neovim is waiting: delete **what**?"
    viz:
      - {type: array, index: false, values: [a, very, very, good, day], tones: {1: amber}}
  - title: "2w"
    text: "Two words. That's the noun."
    viz:
      - {type: array, index: false, values: [a, very, very, good, day], tones: {1: bad, 2: bad}}
  - title: "Done"
    text: "The cursor's on the next word, ready for the next sentence."
    viz:
      - {type: array, index: false, values: [a, good, day], tones: {1: active}}
:::

And if you double the verb, it means **the whole line**: `dd`, `cc`, `yy`, `>>`. `3dd` three lines.

## Text objects: the thing I'm in

Motions start at the cursor. But often you're **in the middle** of something. You want "this word", "this text in quotes".

Text objects have two letters. First `i` (*inside*) or `a` (*around*), then what:

:::compare
title: "call(\"hello world\", 42), cursor somewhere in hello"
tabs:
  - label: 'ci"'
    text: |
      Change **inside** the quotes: `call("|", 42)`. The quotes remain, you're typing between them.
  - label: 'da"'
    text: |
      Delete **with** the quotes: `call(, 42)`.
  - label: "di("
    text: |
      Everything inside the brackets: `call()`.
  - label: "ciw"
    text: |
      Only the word: `call("| world", 42)`.
:::

**It doesn't matter where in it your cursor is.** You don't have to go to the beginning first. For quotes and brackets it doesn't even have to be inside: with `ci"`, Neovim looks for the next pair to the right in the line.

:::cards
title: The most useful nouns
items:
  - {front: "`iw`, `aw`", back: "Word. With `aw` the space goes too, for deleting that's better."}
  - {front: "`i\"`, `i'`, and with a backtick", back: "In quotation marks."}
  - {front: "`i(`, `i[`, `i{`", back: "In brackets. `i{` in most languages is the body of the function."}
  - {front: "`ip`, `ap`", back: "Paragraph, so everything up to the empty line."}
  - {front: "`it`", back: "Content of an HTML tag."}
:::

:::quiz
questions:
  - q: "`name = 'Asha'`, cursor on the `h`. You want to write a different name. What do you type?"
    options: ["dw, i", "x four times", "dd", "ci' and then the new name"]
    answer: 4
    why: "Change, inside, quotation mark."
  - q: "You've never seen `gUiw`. `gU` means \"to capital letters\". What does it do?"
    options: ["Error", "Deletes the word", "Writes the word in capitals", "Jumps"]
    answer: 3
    why: "Exactly that's the effect of a language: you understand sentences you've never heard."
:::

## The dot

`.` repeats the **last change**, completely, with the typed text.

You want to rename `cost` to `price`, in four places, but not in the fifth:

:::order
prompt: "Rename, with a look each time"
items:
  - "`/cost` and Enter: to the first one"
  - "`ciwprice` and `Esc`: changed"
  - "`n`: to the next"
  - "`.`: same change. Or `n` once more, if not this one"
why: "Two keys per place, and you decide each time. That's why it's worth formulating changes as **one** sentence: `ciw` can be repeated, \"walk to the front, press x four times, i, type\" can't."
:::

:::sort
prompt: "Which verb?"
buckets: [d, c, y, ">"]
items:
  - {text: "Replace the arguments of a function by others", into: c, why: "`ci(`, and you're already typing."}
  - {text: "Throw away a whole function", into: d, why: "`dap` if there are empty lines around it."}
  - {text: "Copy a paragraph somewhere else", into: y, why: "`yip`, go there, `p`."}
  - {text: "Indent a block", into: ">", why: "`>i{`, more with `.`"}
:::

:::note
kind: insight
title: Why this is worth more than a list of shortcuts
text: "8 verbs × 20 nouns = 160 commands, learned with 28 words. If a plugin adds **one** noun (say, `if` for \"in the function\", using tree-sitter), you immediately get eight new commands. That's why this idea has lived for more than 40 years, and you can find it in nearly all editors as a mode."
:::

:::video
youtube_id: Tk_vqJA4gK4
title: "Higher Level Editing with Vim Text Objects"
channel: matt-savvy
minutes: 4
why: "Shows with real code how text objects replace moving about."
:::

:::think
prompt: |
  In a file there are 12 calls such as `log("start", user)`. You want: in every one of them, `level="info", ` in front of the first argument. Which change do you formulate so that the dot repeats it, and how do you move from place to place? Then: when would you rather do it differently?
answer: |
  The change has to be complete in itself and not depend on where exactly the cursor's standing in the line.

  1. `/log(` and `Enter`. The cursor's on the `l`.
  2. How do you insert after the bracket, repeatable? `f(` is a **motion** and isn't repeated by the dot. So make the search land in the right place: `/log(/e` puts the cursor at the **end** of the match, so on the bracket.
  3. `a` (after it), type `level="info", `, `Esc`.
  4. `n` and `.`, eleven times.

  The trick in general: let the search do the moving, and the dot do the changing. Everything that's between them breaks the rhythm.

  Otherwise:

  - Really **all**, without looking? `:%s/log(/log(level="info", /g`. One line. (Its own lesson.)
  - In several files? Quickfix and `:cdo`, or let the language server or an agent do it.
  - Does the change consist of several steps (delete an argument, turn it round, insert)? A macro.

  Rule of thumb: up to about five places by hand with `.`, above that `:s`, if it's simple, otherwise a macro. If it takes longer to think about it than to do it, just do it.
:::
