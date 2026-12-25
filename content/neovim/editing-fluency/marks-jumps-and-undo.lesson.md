---
title: Bookmarks, breadcrumbs and a time machine
level: intermediate
minutes: 10
summary: "Put a finger in the book, look something up at the back, return. Neovim has fingers without end (marks), strews breadcrumbs by itself (jumps), and forgets nothing you've ever written, not even after \"undo, then type something else\"."
outcomes:
  - Remember places and return to them
  - Go back the way you came
  - Get back a change that seems lost
  - Keep undo beyond quitting
key_points:
  - "ma puts a mark, 'a jumps to the line, backtick a to the exact position."
  - Capital letters apply across files.
  - "Ctrl-o back, Ctrl-i forward. The most important pair of all."
  - "g; goes to the last changes."
  - Undo is a tree. Nothing's thrown away.
references:
  - {kind: docs, title: "Marks and jumps", url: "https://neovim.io/doc/user/motion/", source: Neovim, minutes: 12, why: "All the automatic marks, and what counts as a jump."}
  - {kind: docs, title: "Undo and redo", url: "https://neovim.io/doc/user/undo/", source: Neovim, minutes: 10, why: "The tree explained with a small example, plus undo files."}
  - {kind: docs, title: "Moving around", url: "https://neovim.io/doc/user/usr_03/", source: Neovim, minutes: 10, why: "The section \"Using marks\" for the start."}
interview:
  - q: How is undo in Vim different from other editors?
    level: intermediate
    a: "It's a tree. If I undo three steps and then type something, the other three aren't lost but in another branch. With g- I go back through all states in time, with :earlier 10m to where I was ten minutes ago. And with undofile it survives closing the file."
  - q: What goes into the jump list?
    level: intermediate
    a: "Large movements: searches, G, going to the definition, opening files. Not w or j. Ctrl-o goes back in it, Ctrl-i forward, across files. That's why I can look at a function in depth and return with Ctrl-o a few times."
---
You're reading a thick book. A footnote refers to page 340. What do you do? You leave **a finger** in your page, look, and come back.

## Fingers: marks

`ma` puts mark `a` here. Later:

- `'a`: to the **line**
- `` `a ``: to the exact **character**

26 letters per file. And with a **capital letter** the mark also knows the file: `mT` in the test, and from everywhere `'T` takes you there. For the three files you live in this week.

:::cards
title: Neovim sets these by itself
items:
  - {front: "`` `. ``", back: "Where you last changed something. Worth gold after looking around."}
  - {front: "`` `^ ``", back: "Where you last left insert mode. `gi` goes there and inserts at once."}
  - {front: "`''` (twice)", back: "Before the last jump. Back and forth."}
  - {front: "`'<` and `'>`", back: "Beginning and end of the last selection. `gv` selects it again."}
  - {front: "`` `\" ``", back: "Where you were when you last closed this file."}
:::

## Breadcrumbs: Ctrl-o

This one you'll use a hundred times a day, and nobody has to prepare anything for it. Every **large** jump (a search, `G`, going to a definition, opening a file) is noted by itself.

**`Ctrl-o`** goes back, step by step, across files. **`Ctrl-i`** forward again.

:::slides
title: Three functions deep, and back
nodes:
  a: doc 0,1.4 app.py | line 40
  b: doc 5,1.4 cart.py | line 12
  c: doc 10,1.4 tax.py | line 88
frames:
  - title: "Ctrl-]: what does total() do?"
    links: ["a ~> b"]
    text: "Neovim notes: came from app.py 40."
    hot: [b]
  - title: "Ctrl-]: and tax()?"
    links: ["a -> b", "b ~> c"]
    text: "Also noted: cart.py 12."
    hot: [c]
  - title: "Ctrl-o, Ctrl-o"
    links: ["c ~> b", "b ~> a"]
    text: "Back at line 40, without having remembered anything."
    hot: [a]
:::

And the second list: **`g;`** goes to the places where you've **changed** something, one after the other, `g,` forward again.

:::quiz
questions:
  - q: "You're writing at line 300, look at the imports with `gg`, and want to go on typing where you were. The quickest way?"
    options: ["300G and look", "/ and search", "u", "gi"]
    answer: 4
    why: "`gi` = go to the place where you last inserted, and insert. (`Ctrl-o` works too, but then you still need `i`.)"
  - q: "`Ctrl-o` jumps past where you wanted to go, since you only moved there with `j`. Why?"
    options: ["Small movements aren't jumps and aren't noted. If a place is important: mark it, or 12G instead of jjj", "A bug", "The list's full", "Because of the mouse"]
    answer: 1
    why: "Otherwise the list would be full of single steps and useless."
:::

## The time machine

Everywhere else: you undo three steps, type one letter, and the three are gone **for ever**. Everybody has cursed at this once.

In Neovim it's a **tree**:

:::slides
title: Undo doesn't forget
nodes:
  o: note 0,1.6 empty
  a: note 4,1.6 one
  b: note 8,0 one two
  c: note 8,3.2 one three
frames:
  - title: "Written"
    text: "`one`, then `two`."
    links: ["o -> a", "a ~> b"]
    hot: [b]
  - title: "u"
    text: "Back to `one`."
    links: ["o -> a", "a -> b"]
    hot: [a]
  - title: "Something else typed"
    text: "A new branch. `u` and `Ctrl-r` only move on this one, the version with `two` seems to be gone."
    links: ["o -> a", "a -> b", "a ~> c"]
    hot: [c]
  - title: "g-"
    text: "Goes back **in time** and not along the branch. The state before that in time was `one two`, and there it is again."
    links: ["o -> a", "a -> b", "a -> c", "c ~> b: g-"]
    hot: [b]
:::

:::compare
title: Moving through time
tabs:
  - label: "u / Ctrl-r"
    text: |
      Along the current branch. For the everyday.
  - label: "g- / g+"
    text: |
      Through **all** states, in the order in which they came about.
  - label: ":earlier 10m"
    text: |
      As it was ten minutes ago. Also `30s`, `2h`, or `1f` = as at the last save. `:later` in the other direction.
  - label: ":Undotree"
    text: |
      Shows the tree next to the text and lets you walk around in it. Supplied since 0.12, switch on with `:packadd nvim.undotree`. For older versions there's a plugin of the same name.
:::

:::sort
prompt: "What helps?"
buckets: [u, g-, "Ctrl-o", mark]
items:
  - {text: "Deleted a line by mistake", into: u, why: "The simple case."}
  - {text: "Undone too much, then typed, and now I miss the old thing", into: g-, why: "Another branch."}
  - {text: "I was somewhere else before I looked at this function", into: "Ctrl-o", why: "The breadcrumbs."}
  - {text: "I'll need this place five times today", into: mark, why: "`mA`, later `'A`."}
:::

## Even after quitting

`vim.o.undofile = true` stores the tree on the disk. Tomorrow you open the file and press `u`, and yesterday's undone. Put it in your configuration, it's one of the few settings everybody wants.

:::order
prompt: "\"It worked an hour ago!\""
items:
  - "Don't quit, don't save"
  - "`:earlier 1h`"
  - "Look: is this it? Otherwise `:earlier 10m`, `:later 5m`"
  - "Copy what you need: `\"ayip`"
  - "`:later 9999f` back to now, and `\"ap`"
why: "This way you don't have to choose between then and now, you just fetch the piece."
:::

:::note
kind: warning
title: It doesn't replace Git
text: "The undo tree belongs to one file on one computer. If something else rewrites the file (a formatter, an agent, `git switch`), it's one large step or even the end of the tree. For everything that matters: commit."
:::

:::video
youtube_id: Q19qKdV1n2w
title: "Never Get Lost In Your Buffers Again | Vim Marks"
channel: matt-savvy
minutes: 5
why: "Marks in several files, with everyday examples."
:::

:::think
prompt: |
  You're looking for a bug and go: `app.py` → definition → search → another file → definition → `G` → reference. After ten minutes you've found it, but you're seven jumps away from where you wanted to change something. How do you get back, and how would you have prepared for it if you'd known that it would be a longer trip?
answer: |
  **Back:** seven times `Ctrl-o`. Or `:jumps`, there's the list with numbers, and `7<Ctrl-o>` in one go. If you'd already changed something at the starting point: `` `. `` works if it's in the same file.

  **Prepared:** `mA` (capital letter) before you set off. Then `'A` from anywhere. That's the finger in the book.

  You can also go the other way: leave the starting point standing. `Ctrl-w v` opens a second window, and you do the trip there. At the end `Ctrl-w c`, and the first hasn't moved. For "I only want to have a look" this is the calmest solution, since you see both.

  Which when?

  - Don't know that it'll be long: `Ctrl-o`, it's always there.
  - Know that you'll come back several times: a mark.
  - Want to compare both: a window.

  Notice what they've got in common: none of these requires you to know file names or line numbers. You navigate by "where was I?" That's how people think. Whoever searches through a file tree ten times a day in order to go back somewhere is doing by hand what the editor's already written down.
:::
