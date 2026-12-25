---
title: The letter, the desk and the window onto it
level: beginner
minutes: 9
summary: "In other editors a tab is a file. In Neovim it's three things: the text in memory, a window through which you look at it, and an arrangement of windows. Once that's clear, you'll stop being surprised that something's still open although you closed it."
outcomes:
  - Tell buffers, windows and tab pages apart
  - Open several files and switch between them
  - Split the screen and move about in it
  - Not lose changes when closing
key_points:
  - A buffer is a file in memory. A window shows a buffer.
  - Closing a window doesn't close the buffer.
  - "Ctrl-^ jumps between the last two files."
  - "Ctrl-w and a direction changes the window."
  - Tab pages are arrangements, not files.
references:
  - {kind: docs, title: "Editing more than one file", url: "https://neovim.io/doc/user/usr_07/", source: Neovim, minutes: 12, why: "Opening, switching, copying between files."}
  - {kind: docs, title: "Splitting windows", url: "https://neovim.io/doc/user/usr_08/", source: Neovim, minutes: 12, why: "Splitting, resizing, moving, and tab pages at the end."}
  - {kind: docs, title: "Windows", url: "https://neovim.io/doc/user/windows/", source: Neovim, minutes: 20, why: "The reference. The beginning has the best definition of the three words."}
interview:
  - q: What's the difference between a buffer, a window and a tab in Vim?
    level: beginner
    a: "A buffer is the text of a file in memory. A window is a view of a buffer, several windows can show the same one. A tab page is an arrangement of windows. So a tab isn't a file as in other editors, and most people work with many buffers in one or two windows and rarely use tabs."
  - q: What's a hidden buffer?
    level: intermediate
    a: "One that's loaded but not shown in any window. In Neovim the option hidden is on by default, so I can leave a changed file without saving, the changes stay in memory. When quitting, Neovim warns me about it."
---
You're writing three letters. They're all lying **on the desk**, begun. You've got a magnifying glass, and through it you look at *one* of them.

If you put the glass on another letter, the first one isn't gone. It's still lying there, with your half sentence. And with two glasses, you can look at two letters at once, or at two places of the same one.

- The letter on the desk: **buffer**
- The glass: **window**
- A particular arrangement of glasses: **tab page**

:::slides
title: Three layers
nodes:
  f: db 0,1.6 Disk | app.py, test.py, notes.md
  b1: doc 5,0 app.py
  b2: doc 5,1.6 test.py | changed
  b3: doc 5,3.2 notes.md
  w1: panel 10,0 Window 1
  w2: panel 10,2.4 Window 2
frames:
  - title: "Buffers: loaded into memory"
    text: "`nvim app.py test.py notes.md` loads three. Changes are made here and not on the disk, until `:w`."
    links: ["f ~> b1", "f ~> b2", "f ~> b3"]
    hot: [b1, b2, b3]
  - title: "A window shows one"
    text: "You see one, the others are waiting."
    links: ["b1 ~> w1"]
    hot: [w1]
  - title: "Two windows"
    text: "Code on the left, test on the right."
    links: ["b1 -> w1", "b2 ~> w2"]
    hot: [w1, w2]
  - title: "Closing a window"
    text: "`:q` closes window 2. `test.py` stays loaded, with all its changes. Nothing's lost."
    links: ["b1 -> w1"]
    hot: [b2]
:::

## Several files

:::cards
title: Open and switch
items:
  - {front: "`:e src/app.py`", back: "Open. `Tab` completes the path."}
  - {front: "`:ls`", back: "Which are loaded? `%` is the current, `#` the previous, `+` means changed."}
  - {front: "`:b test`", back: "To the buffer that has \"test\" in its name. A part of the name's enough."}
  - {front: "`Ctrl-^`", back: "Back and forth between the last two. The most useful key in this lesson. (On many keyboards `Ctrl-6`.)"}
  - {front: "`]b`, `[b`", back: "Next, previous. Built in since 0.11."}
  - {front: "`:bd`", back: "Take the buffer off the desk."}
:::

In everyday life with 50 files, you'll use a picker that searches as you type (comes later). But it does the same thing underneath: puts a buffer in a window.

:::quiz
questions:
  - q: "You've changed `app.py`, not saved it, and switched to `test.py` with `:e`. Is the change lost?"
    options: ["Yes", "No: the buffer remains in memory, :ls shows a + on it", "Only without a plugin", "It was saved automatically"]
    answer: 2
    why: "Still, it's only in memory. `:wa` saves all."
  - q: "Two windows show the same file. You type in the left one. What happens on the right?"
    options: ["Nothing", "An error", "Only after saving", "You see the change at once: there's only one buffer"]
    answer: 4
    why: "Practical in long files: the definition on top, the use below."
:::

## Splitting

`:sp file` splits horizontally, `:vsp file` side by side. Everything else begins with **`Ctrl-w`**:

:::compare
title: Ctrl-w, and then
tabs:
  - label: Go there
    text: |
      `h` `j` `k` `l`: to the window left, below, above, right. The same directions as always.
  - label: Arrange
    text: |
      `=` all the same size, `_` as high as possible, `|` as wide as possible. `H` `J` `K` `L` (capitals!) move the window to the edge.
  - label: Close
    text: |
      `c` this one, `o` ("only") all the others.
  - label: Open
    text: |
      `s`, `v` split. `f` opens the file whose name is under the cursor in a new window.
:::

:::sort
prompt: "What closes what?"
buckets: [Window, Buffer, Everything]
items:
  - {text: "`:q` with two windows open", into: Window, why: "The text stays loaded."}
  - {text: "`:bd`", into: Buffer, why: "Unloads it, and with it the windows that showed it."}
  - {text: "`:qa`", into: Everything, why: "Quit all. If something's unsaved, it stops and tells you."}
  - {text: "`Ctrl-w o`", into: Window, why: "All except this one."}
:::

## And tabs?

`:tabnew`, `gt` next, `gT` previous. A tab page is an **arrangement of windows**, a second desk: in one the code with the test, in the other the documentation in three columns.

If you try to use it like "one tab per file" in the browser, you'll be working against the editor. Take buffers for that.

:::order
prompt: "Code and test side by side"
items:
  - "`nvim app.py`"
  - "`:vsp test_app.py`"
  - "`Ctrl-w l`: over to the test"
  - "Change something, `:w`"
  - "`Ctrl-w h`: back to the code"
  - "`Ctrl-w o`: only the code again"
why: "`Ctrl-w` comes up so often that many people put `Ctrl-h/j/k/l` directly on it. In the lesson on keymaps you'll do that yourself."
:::

:::note
kind: tip
title: The file changed outside
text: "A coding agent or `git switch` changes files while they're open in your editor. If you haven't changed anything yourself, Neovim reloads them (`autoread`; since 0.13 immediately, before that when you return to the window; `:checktime` forces it). If you **have**, it asks. Then don't just press `L` for load. First look: `:w !diff % -`."
:::

:::video
youtube_id: htUMvXINZCA
title: "Buffers, Windows, and Tabs! OH MY!"
channel: TJ DeVries
minutes: 7
why: "One of the Neovim maintainers clears up exactly this confusion."
:::

:::think
prompt: |
  A colleague comes from VS Code and installs a plugin that shows buffers as tabs at the top. After a week: 40 tabs, half of them cut off, and they're clicking around looking for things. "This is no better than before." What would you suggest?
answer: |
  The bar at the top answers the question "**what's open?**". In practice, you're asking a different one: "**where do I want to go?**" With 40 files, nobody finds an answer to the second by looking at the first. That's just as true in VS Code, by the way.

  Instead:

  1. **Switching between two**, that's most of it: `Ctrl-^`. Code and test, back and forth, one key.
  2. **To a known file:** a picker. Three letters of the name and Enter, that takes a second, whether it's open or not. "Is it open?" stops being a question.
  3. **To a place in the code:** go to the definition (`Ctrl-]`), references (`grr`), and back with `Ctrl-o`. You don't navigate by files then but by meaning.
  4. **Three or four files you're constantly working on today:** marks with a capital letter (`mA`, later `'A`), or a plugin such as Harpoon.

  Then switch off the bar for a week as an experiment. Most people don't put it back.

  And 40 open buffers do no harm: they need hardly any memory, and nobody has to clear them up. The feeling "I must close something" comes from the bar, not from the editor.
:::
