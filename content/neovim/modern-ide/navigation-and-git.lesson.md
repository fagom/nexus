---
title: Finding your way round a strange town
level: advanced
minutes: 11
summary: "On the first day in a strange town, you need three things: a search (\"where's the station?\"), signs (\"straight on here\") and a memory (\"I came from there\"). In a project with 4,000 files it's the same. Plus: seeing what's changed since yesterday, right at the edge of the text."
outcomes:
  - Get to any file and any place in seconds
  - Combine picker, language server and jump list
  - See, stage and discard changes from the editor
  - Resolve merge conflicts with three windows
key_points:
  - Don't look through folders. Search for names or contents.
  - "Picker to go there, LSP to go on, Ctrl-o to come back."
  - "gitsigns shows hunks at the edge, ]c goes to the next one."
  - Stage single hunks instead of whole files.
  - "Diff mode, do fetches, dp gives."
references:
  - {kind: code, title: "fzf-lua", url: "https://github.com/ibhagwan/fzf-lua", source: ibhagwan, minutes: 10, why: "One of the fast pickers. The README lists everything that can be searched."}
  - {kind: code, title: "gitsigns.nvim", url: "https://github.com/lewis6991/gitsigns.nvim", source: Lewis Russell, minutes: 10, why: "Signs at the edge, staging hunks, blame. With recommended keys to copy."}
  - {kind: docs, title: "Diff mode", url: "https://neovim.io/doc/user/diff/", source: Neovim, minutes: 15, why: "Comparing, jumping, taking over, also with three files."}
interview:
  - q: How do you find your way around an unfamiliar codebase?
    level: advanced
    a: "From the outside in. First the entrance: main, the routes, the tests. Then I take one concrete case, for example an HTTP request, search for its path as text and follow it with go to definition down to the database, with Ctrl-o back. Whatever's important gets a mark. The git log of the central files tells me what's often changed. Reading folder by folder hardly brings anything."
  - q: How do fuzzy finders work?
    level: advanced
    a: "They filter a list by whether the typed letters occur in this order, and evaluate the hits: contiguous letters, beginnings of words and the file name instead of the path count more. The list comes from an external program such as fd or ripgrep, and is filtered while it's still arriving, that's why it's quick even with many files."
---
You're standing in a strange town and want to go to the station. You don't walk down every street. You search, follow the signs, and remember where you came from.

A project with 4,000 files is a town. The file tree at the side is a list of all the streets: complete, and useless if you want to go somewhere.

## Three questions

:::slides
title: How do I get there?
nodes:
  q: user 0,1.6 You
  p: search 5,0 Picker | search
  l: service 5,1.6 Language server | signs
  j: clock 5,3.2 Jump list | memory
  z: doc 11,1.6 The place
frames:
  - title: "\"I know what it's called\""
    text: "A picker: a few letters of the file name. `crtpy` finds `src/shop/cart.py`."
    links: ["q -> p", "p ~> z"]
    hot: [p]
  - title: "\"I know what's in it\""
    text: "The same picker, with ripgrep over all the contents. For instance the text of an error message."
    links: ["q -> p", "p ~> z"]
    hot: [p]
  - title: "\"I'm standing in front of it\""
    text: "The cursor's on `total()`. `Ctrl-]` to the definition, `grr` to all the callers."
    links: ["q -> l", "l ~> z"]
    hot: [l]
  - title: "\"Where was I?\""
    text: "`Ctrl-o`."
    links: ["q -> j", "j ~> z"]
    hot: [j]
:::

With these four you reach practically everything. Without a tree, without a mouse.

:::compare
title: Which picker?
tabs:
  - label: fzf-lua
    text: |
      Uses the program `fzf`. Very fast, even in gigantic projects.
  - label: telescope.nvim
    text: |
      The best known, with the most extensions. Slower with very many files.
  - label: mini.pick, snacks.picker
    text: |
      Parts of larger collections. Good if you use these anyway.
  - label: Built in
    text: |
      `:set path+=**`, then `:find cart*` with `Tab`. And `:grep`. Goes everywhere, on the server too.
:::

```lua
-- not run here: needs fzf-lua
local map = vim.keymap.set
map('n', '<leader>f', '<cmd>FzfLua files<cr>', { desc = 'Find files' })
map('n', '<leader>/', '<cmd>FzfLua live_grep<cr>', { desc = 'Search in the project' })
map('n', '<leader>b', '<cmd>FzfLua buffers<cr>', { desc = 'Open files' })
map('n', '<leader>r', '<cmd>FzfLua resume<cr>', { desc = 'Last search again' })
```

The last one's underestimated: back to the search from just now, with everything you'd typed.

:::quiz
questions:
  - q: "A user reports: \"Payment could not be processed (E-417)\". You don't know the project. Where do you begin?"
    options: ["Search for E-417 or the text in the whole project, then grr on what you find", "Read the README", "Go through all folders", "Ask somebody"]
    answer: 1
    why: "A text from the outside is the best entrance. From there on, the signs lead you."
  - q: "You've found 30 places in the picker and want to work through all of them. What now?"
    options: ["Reopen the picker 30 times", "Write them down", "Send them to the quickfix list (usually Ctrl-q, or Alt-q in fzf-lua), then ]q", "30 windows"]
    answer: 3
    why: "The picker's for finding, the list for working through."
:::

## What's changed?

**gitsigns** draws a line at the edge: new, changed, deleted. You see at a glance where you were at work.

It does this with something quite simple: `git diff -U0`. The headers say it all:

```lua
local diff = [[
@@ -4 +4,2 @@ def total(cart):
@@ -20,3 +21,0 @@ def tax(sum):]]
for start, count in diff:gmatch('@@ %-%S+ %+(%d+),?(%d*) @@') do
  count = count == '' and 1 or tonumber(count)
  print('line ' .. start .. ', ' .. count .. ' new')
end
--> line 4, 2 new
--> line 21, 0 new
```

`+4,2`: from line 4 on, two new lines. `+21,0`: something was only deleted here.

:::cards
title: Usual keys (from the gitsigns README)
items:
  - {front: "`]c`, `[c`", back: "Next, previous change."}
  - {front: "`<leader>hp`", back: "Show the hunk: what was there before?"}
  - {front: "`<leader>hs`", back: "**Stage** only this hunk. The simplest way to clean commits."}
  - {front: "`<leader>hr`", back: "Discard this hunk. For forgotten print lines."}
  - {front: "`<leader>hb`", back: "Who wrote this line, and why?"}
:::

:::sort
prompt: "Which tool for Git?"
buckets: [gitsigns, "Git interface", Terminal]
items:
  - {text: "Stage a single hunk while writing", into: gitsigns, why: "You're there already."}
  - {text: "Look through all the changes and write the commit", into: Git interface, why: "vim-fugitive (`:Git`), Neogit or lazygit in a terminal window."}
  - {text: "Interactive rebase over 8 commits", into: Terminal, why: "Or lazygit. Neovim opens as the editor for the list anyway."}
  - {text: "\"What was in this line before?\"", into: gitsigns, why: "Preview."}
:::

## Comparing

`nvim -d old.py new.py`, or `:diffthis` in two windows:

- `]c` / `[c`: from difference to difference
- `do` (*diff obtain*): fetch from the other one
- `dp` (*diff put*): give to the other one

:::order
prompt: "A merge conflict with `git mergetool` (tool nvimdiff)"
items:
  - "At the top three windows: LOCAL, BASE, REMOTE. Below: the result"
  - "`]c` to the next conflict"
  - "Compare both sides with BASE: what did each one want?"
  - "Take one with `:diffget LO` or `:diffget RE`, or write it yourself"
  - "`:wqa`, and run the tests"
why: "`:cq` instead quits with an error, and Git leaves the file as unresolved. For most small conflicts it's quicker to edit the markers directly."
:::

:::note
kind: tip
title: Read what an agent has done
text: "If a coding agent has changed 12 files, you don't want to read 12 files but 12 changes. `:DiffTool` (supplied from 0.12, `:packadd nvim.difftool`) compares entire directories, diffview.nvim and codediff do the same for Git states. `]c`, read, `do` for what you don't want. Reviewing is becoming the main thing you do in the editor. Set it up well."
:::

:::video
youtube_id: IyBAuDPzdFY
title: "The ULTIMATE Git workflow using Neovim's Fugitive, Telescope & Git-Signs!"
channel: DevOps Toolbox
minutes: 7
why: "Changes, staging, commit and searching in one flow."
:::

:::think
prompt: |
  First day in a new job. 4,000 files, no colleague has time before the afternoon. You're supposed to understand how an order gets into the database. Plan the first hour, with concrete keys.
answer: |
  **0 to 10 minutes: the entrance.** Not into the code, but into the running application. Place an order in the test environment, with the network view open: `POST /api/orders`. Now I've got a text from the outside.

  **10 to 30: follow the thread.** Search the project for `/orders` (`<leader>/`). Three hits: a route, a test, documentation. To the route. `mR` (a mark, capital letter): this is the beginning. `Ctrl-]` on the function called. And again. At each fork: down the path that sounds like "save". `Ctrl-o` if it was the wrong one.

  At the database: `mD`. Now the two ends are fixed: `'R` and `'D`.

  **30 to 40: the test.** The hit from the first search. A test for orders shows which data comes in and what's expected. The best documentation, since it's executed. Run it. Set a breakpoint in the middle, or a log line: does it really go through here?

  **40 to 50: what's alive?** `git log --oneline -20 --` for the three most important files. What was changed last, by whom? That's who I'll ask in the afternoon.

  **50 to 60: write it down.** Ten lines: route → service → checking → database → message to the warehouse. With questions: "Why's the stock checked twice?" With this I don't go to my colleague with "explain everything to me", but with three precise questions.

  An agent can do that too, by the way: "Show me the way of an order, with files and lines." I'd do it, and *then* walk the route myself. The report spares me the searching. But only by walking do I learn the town.
:::
