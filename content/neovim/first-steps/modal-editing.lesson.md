---
title: One keyboard, two jobs
level: beginner
minutes: 9
summary: "On a camera, the same dial does something different for photos than for films. In Neovim the letter keys do too: sometimes they write, usually they command. That sounds odd for a day. After a week you'll wonder why your other editor wastes 26 keys only on writing."
outcomes:
  - Explain what a mode is and why there are several
  - Open, change, save and close a file
  - Get out of any situation
  - Judge whether learning it is worth it
key_points:
  - Normal mode is home. You only leave it to type.
  - Esc always takes you home.
  - "i to insert, :w to save, :q to quit, :q! to quit without saving."
  - Keys are a language. Small words combine into sentences.
references:
  - {kind: docs, title: "The first steps in Vim", url: "https://neovim.io/doc/user/usr_02/", source: Neovim, minutes: 12, why: "The official start: inserting, moving, undoing, quitting."}
  - {kind: article, title: "Vim Commands: A Beginner Guide with Examples", url: "https://thevaluable.dev/vim-commands-beginner/", source: Matthieu Cneude, minutes: 20, why: "Written warmly, with exercises, up to the first useful day."}
  - {kind: docs, title: "Nvim reference manual, modes", url: "https://neovim.io/doc/user/intro/", source: Neovim, minutes: 10, why: "All the modes in detail, if you want to know precisely."}
interview:
  - q: Why does Vim have modes?
    level: beginner
    a: "Because most of the time in an editor goes on reading, moving and changing, not on typing new text. If letters are commands in this phase, there are short, single keys for it, without Ctrl and mouse. And these commands can be combined, counted, repeated and recorded."
  - q: What's the difference between Vim and Neovim?
    level: beginner
    a: "Neovim is a fork of Vim from 2014 with the same editing language. The differences are inside: Lua as the configuration language, a built-in client for language servers, tree-sitter, an API for plugins and other programs. Whoever can use one can use the other."
---
A camera has a dial on top. If it's set to "photo", the ring changes the exposure time. Set to "film", the same ring changes the volume. Nobody finds that strange: a camera has few buttons and many tasks.

Neovim does the same with your **letters**.

- In one mode, `d` writes a "d".
- In the other, `d` means "delete".

Why? Think about what you really do in an editor. You read. You look for a place. You change two words. You move a line. **Typing new text is the smaller part.** So Neovim starts in the mode for everything else.

## Four modes

:::slides
title: Where you are and how you get back
nodes:
  n: panel 5,1.6 NORMAL | home
  i: doc 0,0 INSERT | typing
  v: doc 10,0 VISUAL | selecting
  c: tool 5,3.8 COMMAND | after the colon
frames:
  - title: "Normal: home"
    text: "Here you start, and here you return. Letters are commands."
    hot: [n]
  - title: "i: insert"
    text: "Now letters are letters, as in every other editor. At the bottom it says `-- INSERT --`. Back with `Esc`."
    links: ["n ~> i: i", "i ~> n: Esc"]
    hot: [i]
  - title: "v: select"
    text: "Movements extend the selection, then a command does something with it."
    links: ["n ~> v: v", "v ~> n: Esc"]
    hot: [v]
  - title: "The colon: commands with names"
    text: "`:w` saves, `:q` quits. Enter carries it out."
    links: ["n ~> c: colon", "c ~> n: Enter or Esc"]
    hot: [c]
:::

If you're ever lost: **press `Esc` twice.** You're home. This always works.

## Your first two minutes

Open a terminal and type `nvim notes.txt`. Then:

:::order
prompt: "Write a line, save, quit"
items:
  - "`i`: insert"
  - "Type `Buy milk`"
  - "`Esc`: back to normal"
  - "`:w` and Enter: save"
  - "`:q` and Enter: quit"
why: "If you type `:w` in insert mode, it simply says \":w\" in your text. That happens to everybody. `Esc`, `u` (undo), once more."
:::

You've now answered the most famous question about this editor: how to get out.

:::cards
title: The emergency kit
items:
  - {front: "`:q!`", back: "Quit and **throw away** the changes. The way out if you've messed something up."}
  - {front: "`:wq` or `ZZ`", back: "Save and quit."}
  - {front: "`u`", back: "Undo. As often as you like."}
  - {front: "`Ctrl-r`", back: "Redo."}
  - {front: "`:Tutor`", back: "A tutorial for half an hour, built in. Do it today."}
:::

:::quiz
questions:
  - q: "You type `hello` in normal mode, and strange things happen. What was going on?"
    options: ["Neovim's broken", "The keyboard's set wrongly", "Each letter was a command: h left, e to the end of the word, l and l right, o opens a new line and inserts", "The file is read-only"]
    answer: 3
    why: "`Esc`, `u`, and nothing's happened."
  - q: "`:q` answers: `E37: No write since last change (add ! to override)`. What does it want to say?"
    options: ["You've changed something. :w first, or :q! to throw it away", "An error in the file", "The disk's full", "You need a plugin"]
    answer: 1
    why: "Read the messages. They're short, but nearly always say what you can do."
:::

## Several ways in

`i` isn't the only way to insert. The others save you walking there first:

:::compare
title: Where do you start typing?
tabs:
  - label: "i / a"
    text: |
      `i` before the cursor, `a` after it.
  - label: "I / A"
    text: |
      `I` at the beginning of the line, `A` at the end. `A` is probably the one you'll use most: a comma at the end, a comment after it.
  - label: "o / O"
    text: |
      `o` opens a new line below, `O` above, with the right indentation.
:::

There's a system in it: the capital letter is the "larger" variant. You'll see that everywhere.

## Why the effort?

Keys are a **language** here. `d` is "delete", `w` is "word". `dw`: delete a word. `d3w`: delete three. `.` does the last thing again.

In other editors each ability is a key combination that you learn by heart separately. Here you learn 10 verbs and 20 nouns and get 200 sentences.

:::bars
title: Commands from few words
unit: ""
caption: "Verbs × nouns. In the next lessons you'll learn about this many."
items:
  - {label: "Words you learn", value: 30}
  - {label: "Sentences you can say", value: 200}
:::

:::sort
prompt: "Is it worth it for you?"
buckets: ["Yes", Not necessarily]
items:
  - {text: "You work in the terminal or on servers a lot", into: "Yes", why: "It's there everywhere, also via SSH."}
  - {text: "You write or read code for hours every day", into: "Yes", why: "The investment pays off over years."}
  - {text: "You've got a deadline tomorrow", into: Not necessarily, why: "The first week you're slower. Begin next week."}
  - {text: "You like your current editor, but want the keys", into: "Yes", why: "Then take the Vim mode in VS Code or IntelliJ. Same language, familiar house."}
:::

:::note
kind: insight
title: Even if an agent writes the code
text: "More and more code is written by coding agents, often in the terminal. Then you mostly read, jump, check, change small things. That's exactly the part normal mode is made for."
:::

:::note
kind: tip
title: The first week
text: "Don't learn everything. Week 1: `i`, `Esc`, `h j k l`, `:w`, `:q`, `u`. Use it for notes and small files. Take one new thing every day. And don't configure anything yet."
:::

:::video
youtube_id: lWTzqPfy1gE
title: "Vim Motions for absolute beginners!!!"
channel: Dispatch
minutes: 7
why: "Calm start, with the keys visible on the screen."
:::

:::think
prompt: |
  You're on a server, `git commit` has opened an unknown screen with `~` at the left edge. You've typed something, now there's rubbish in it, and it doesn't react to Ctrl-C the way you'd like. What do you do, step by step, if you want to (a) cancel or (b) write the message properly?
answer: |
  First recognise it: `~` at the edge means "there are no more lines here". That's Vim or Neovim.

  First of all, for both: **`Esc`**. Now you're in normal mode, whatever was before.

  **(a) Cancel:** `:q!` and Enter. Without a saved message, Git makes no commit: "Aborting commit due to empty commit message." If you'd already saved something in between, `:cq` is safer: quit with an error code, and Git definitely stops.

  **(b) Properly:** `u` until the rubbish is gone. Then `gg` (to the first line), `O` or `i`, write the message, `Esc`, `:wq`, Enter.

  Whoever can do that is already ahead of a large part of all developers. There's a question about it on Stack Overflow, "How do I exit Vim?", with millions of views.

  And if you want a different editor for Git: `git config --global core.editor nano`. No shame. But do give it a week first.
:::
